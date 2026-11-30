import styles from "./Header.module.css"

function Header() {
  return (
    <nav className={styles['nav']}>
      <div className={styles['nav-info']}>
        <img className={styles['site-logo']} src="/logo.png" />
        <h1 style={{fontWeight: 'bold'}}>AniReco</h1>
      </div>
    </nav>
  )
}

export default Header