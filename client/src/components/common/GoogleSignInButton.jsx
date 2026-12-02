import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import useAuthStore from '../../stores/authStore';

const GOOGLE_GSI_SRC = 'https://accounts.google.com/gsi/client';

export default function GoogleSignInButton({ redirectTo = '/dashboard' }) {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim();
  const buttonRef = useRef(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loadFailed, setLoadFailed] = useState(false);
  const { loginWithGoogle } = useAuthStore();
  const navigate = useNavigate();

  useEffect(() => {
    if (!clientId) return;

    let cancelled = false;

    const handleCredentialResponse = async (response) => {
      if (!response?.credential || cancelled) return;
      setIsSubmitting(true);
      try {
        await loginWithGoogle(response.credential);
        toast.success('Đăng nhập bằng Google thành công.');
        navigate(redirectTo, { replace: true });
      } catch (err) {
        toast.error(err.message || 'Đăng nhập bằng Google thất bại.');
      } finally {
        if (!cancelled) setIsSubmitting(false);
      }
    };

    const renderGoogleButton = () => {
      const googleId = window.google?.accounts?.id;
      const buttonHost = buttonRef.current;
      if (cancelled || !googleId || !buttonHost) return;

      googleId.initialize({ client_id: clientId, callback: handleCredentialResponse });
      buttonHost.replaceChildren();
      googleId.renderButton(buttonHost, {
        theme: 'outline',
        size: 'large',
        shape: 'pill',
        text: 'continue_with',
        width: Math.min(400, buttonHost.clientWidth) || undefined,
        locale: 'vi'
      });
    };

    if (window.google?.accounts?.id) {
      renderGoogleButton();
      return () => { cancelled = true; };
    }

    let script = document.querySelector('script[src="' + GOOGLE_GSI_SRC + '"]');
    if (!script) {
      script = document.createElement('script');
      script.src = GOOGLE_GSI_SRC;
      script.async = true;
      document.head.appendChild(script);
    }

    const handleScriptError = () => {
      if (!cancelled) setLoadFailed(true);
      script.remove();
    };
    script.addEventListener('load', renderGoogleButton);
    script.addEventListener('error', handleScriptError);
    return () => {
      cancelled = true;
      script.removeEventListener('load', renderGoogleButton);
      script.removeEventListener('error', handleScriptError);
    };
  }, [clientId, loginWithGoogle, navigate, redirectTo]);

  if (!clientId) {
    return <p className="mt-5 text-sm text-slate-600">Đăng nhập bằng Google chưa được cấu hình.</p>;
  }

  if (loadFailed) {
    return (
      <p className="mt-5 text-sm text-slate-600" role="status">
        Không tải được nút đăng nhập Google. Bạn có thể tải lại trang hoặc đăng nhập bằng email.
      </p>
    );
  }

  return (
    <div className="mt-5">
      <div className="relative flex items-center py-2">
        <div className="flex-grow border-t border-slate-200" />
        <span className="mx-3 flex-shrink text-xs text-slate-600">Hoặc tiếp tục với</span>
        <div className="flex-grow border-t border-slate-200" />
      </div>
      <div
        ref={buttonRef}
        aria-busy={isSubmitting}
        className={isSubmitting ? 'mt-3 flex w-full justify-center pointer-events-none opacity-60' : 'mt-3 flex w-full justify-center'}
      />
    </div>
  );
}
