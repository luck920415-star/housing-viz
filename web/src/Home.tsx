export default function Home() {
  return (
    <div className="page">
      <header>
        <h1>雙北房市互動網站</h1>
        <p className="lead">用互動的方式看臺北市與新北市的住宅使用與房價資料。</p>
      </header>

      <main>
        <ul className="modules">
          <li>
            <h2>空屋之城</h2>
            <p>
              把臺北市與新北市畫成夜晚的城市，暗的窗是低度使用（用電）住宅。可以比較行政區、屋齡與住宅大小之間的差異。低度使用住宅不等於空屋。
            </p>
            <p className="status">
              <a className="button" href="#/vacancy">
                進入空屋之城
              </a>
            </p>
          </li>
          <li>
            <h2>房價猜猜看</h2>
            <p>地圖上出現一筆臺北市的真實成交，猜它的每坪單價，再和實際價格、機器學習模型的預測比較。</p>
            <p className="status">
              <a className="button" href="#/guess">
                開始猜房價
              </a>
            </p>
          </li>
        </ul>
      </main>

      <footer>
        <p>
          資料的提供機關、資料期間與授權列在各模組頁面的最下方。原始碼與處理流程見{' '}
          <a href="https://github.com/luck920415-star/housing-viz">GitHub</a>。
        </p>
      </footer>
    </div>
  )
}
