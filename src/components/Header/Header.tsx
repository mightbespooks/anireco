import { useNavigate, useLocation } from "react-router";
import styles from "./Header.module.css"

function Header() {
  const navigate = useNavigate();
  const location = useLocation();

  const isPresetsPage = location.pathname === "/presets";
  const handleTitleClick = () => {
    if (isPresetsPage) { navigate("/"); }
  };

  return (
    <nav className={styles['nav']}>
      <div className={styles['nav-info']}>
        <img className={styles['site-logo']} src="/logo.png" />
        <h1
          className={styles['title']}
          onClick={handleTitleClick}
          style={{ cursor: isPresetsPage ? "pointer" : "default" }}
          title="Back to recommendations.">
          AniReco
        </h1>
      </div>
    </nav>
  )
}

export default Header