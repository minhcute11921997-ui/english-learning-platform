import { Outlet, Navigate } from 'react-router-dom';
import useAuthStore from '../../stores/authStore';
import Brand from './Brand';
import CraftCover from './CraftCover';

export default function AuthLayout() {
  const { isAuthenticated, isLoading } = useAuthStore();

  if (!isLoading && isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="auth-shell">
      <div className="auth-entry">
        <Brand />
        <section className="auth-form" aria-label="Tài khoản EngLearn">
          <Outlet />
        </section>
      </div>
      <aside className="auth-art" aria-label="Tác phẩm giới thiệu">
        <div className="auth-art-inner">
          <CraftCover />
          <p>Học từ vựng tiếng Anh qua hình ảnh</p>
        </div>
      </aside>
    </div>
  );
}
