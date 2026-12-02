const { randomBytes } = require('node:crypto');
const jwt = require('jsonwebtoken');
const config = require('../config/app');
const AppError = require('../utils/AppError');
const { User } = require('../models');

class AuthService {
  static generateTokens(user) {
    const payload = {
      id: user.id,
      username: user.username,
      email: user.email,
      role: user.role
    };

    const accessToken = jwt.sign(payload, config.jwt.secret, {
      expiresIn: config.jwt.expiresIn
    });

    const refreshToken = jwt.sign({ id: user.id }, config.jwt.refreshSecret, {
      expiresIn: config.jwt.refreshExpiresIn
    });

    return { accessToken, refreshToken };
  }

  static async register({ username, email, password, full_name }) {
    const existingUser = await User.findOne({
      where: {
        [require('sequelize').Op.or]: [{ email }, { username }]
      }
    });

    if (existingUser) {
      if (existingUser.email === email) {
        throw new AppError('Email này đã được sử dụng.', 400);
      }
      throw new AppError('Tên đăng nhập này đã tồn tại.', 400);
    }

    const user = await User.create({
      username,
      email,
      password_hash: password,
      full_name,
      role: 'learner'
    });

    const tokens = this.generateTokens(user);
    return { user, ...tokens };
  }

  static async login({ email, password }) {
    const user = await User.findOne({ where: { email } });
    if (!user) {
      throw new AppError('Email hoặc mật khẩu không chính xác.', 401);
    }

    if (!user.is_active) {
      throw new AppError('Tài khoản của bạn đã bị khóa. Vui lòng liên hệ quản trị viên.', 403);
    }

    const isMatch = await user.comparePassword(password);
    if (!isMatch) {
      throw new AppError('Email hoặc mật khẩu không chính xác.', 401);
    }

    const tokens = this.generateTokens(user);
    return { user, ...tokens };
  }

  static async verifyGoogleCredential(credential, fetchFn = globalThis.fetch) {
    const clientId = config.google?.clientId;
    if (!clientId) {
      throw new AppError('Đăng nhập bằng Google chưa được cấu hình.', 503);
    }

    const verificationUrl = new URL('https://oauth2.googleapis.com/tokeninfo');
    verificationUrl.searchParams.set('id_token', credential);
    let response;
    try {
      response = await fetchFn(verificationUrl, { signal: AbortSignal.timeout(7000) });
    } catch {
      throw new AppError('Chưa kết nối được dịch vụ xác thực Google.', 503);
    }
    if (response.status === 429 || response.status >= 500) {
      throw new AppError('Dịch vụ xác thực Google đang tạm thời bận.', 503);
    }
    if (!response.ok) {
      throw new AppError('Token Google không hợp lệ hoặc đã hết hạn.', 401);
    }

    const payload = await response.json();
    if (payload.aud !== clientId) {
      throw new AppError('Token Google không thuộc ứng dụng này.', 401);
    }
    if (payload.iss !== 'https://accounts.google.com' && payload.iss !== 'accounts.google.com') {
      throw new AppError('Nguồn phát hành token Google không hợp lệ.', 401);
    }
    if (typeof payload.sub !== 'string' || !payload.sub || payload.sub.length > 128 ||
        !Number.isFinite(Number(payload.exp)) || Number(payload.exp) * 1000 <= Date.now()) {
      throw new AppError('Token Google không hợp lệ hoặc đã hết hạn.', 401);
    }
    const email = typeof payload.email === 'string' ? payload.email.trim().toLowerCase() : '';
    if (!email || email.length > 100 || String(payload.email_verified) !== 'true') {
      throw new AppError('Tài khoản Google chưa có địa chỉ email đã xác minh phù hợp.', 401);
    }

    return {
      sub: payload.sub,
      email,
      name: payload.name,
      picture: payload.picture,
      managedEmail: email.endsWith('@gmail.com') || Boolean(payload.hd)
    };
  }

  static async loginWithGoogle({ credential }) {
    if (!credential) throw new AppError('Thiếu thông tin xác thực Google.', 400);
    const profile = await this.verifyGoogleCredential(credential);
    let user = await User.findOne({ where: { google_id: profile.sub } });
    if (!user) {
      if (!profile.managedEmail) {
        throw new AppError('Hãy dùng tài khoản Gmail, Google Workspace hoặc đăng nhập bằng email và mật khẩu.', 403);
      }
      const prefix = profile.email.split('@')[0].replace(/[^a-z0-9]/g, '').slice(0, 30);
      const username = (prefix || 'learner') + randomBytes(8).toString('hex');
      [user] = await User.findOrCreate({
        where: { email: profile.email },
        defaults: {
          google_id: profile.sub,
          username,
          full_name: (profile.name?.trim() || username).slice(0, 100),
          password_hash: randomBytes(32).toString('hex'),
          avatar_url: typeof profile.picture === 'string' ? profile.picture.slice(0, 500) : null,
          role: 'learner'
        }
      });
      if (user.google_id !== profile.sub) {
        throw new AppError('Email này đã có tài khoản. Vui lòng đăng nhập bằng phương thức đã dùng khi đăng ký.', 403);
      }
    }
    if (!user.is_active) {
      throw new AppError('Tài khoản của bạn đã bị khóa. Vui lòng liên hệ quản trị viên.', 403);
    }
    return { user, ...this.generateTokens(user) };
  }

  static async refreshToken(token) {
    if (!token) {
      throw new AppError('Refresh token không hợp lệ.', 400);
    }

    try {
      const decoded = jwt.verify(token, config.jwt.refreshSecret);
      const user = await User.findByPk(decoded.id);

      if (!user || !user.is_active) {
        throw new AppError('Tài khoản không tồn tại hoặc đã bị khóa.', 401);
      }

      const tokens = this.generateTokens(user);
      return { user, ...tokens };
    } catch (err) {
      // Nếu là operational error (như tài khoản bị khóa), rethrow để giữ nguyên message
      if (err.isOperational) throw err;
      throw new AppError('Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.', 401);
    }
  }
}

module.exports = AuthService;
