type ModuleInfo = {
  title: string
  description: string
}

const modules: ModuleInfo[] = [
  {
    title: '空屋之城',
    description:
      '把臺北市與新北市畫成夜晚的城市。亮燈的窗是有人用的住宅，暗的是低度使用（用電）住宅，可以比較行政區與住宅類型之間的差異。低度使用住宅不等於空屋。',
  },
  {
    title: '房價猜猜看',
    description:
      '地圖上出現一筆臺北市的真實成交，猜它的每坪單價，再和實際價格、機器學習模型的預測比較。',
  },
]

export default function App() {
  return (
    <div className="page">
      <header>
        <h1>雙北房市互動網站</h1>
        <p className="lead">用互動的方式看臺北市與新北市的住宅使用與房價資料。</p>
      </header>

      <main>
        <h2>模組</h2>
        <ul className="modules">
          {modules.map((module) => (
            <li key={module.title}>
              <h3>{module.title}</h3>
              <p>{module.description}</p>
              <p className="status">製作中</p>
            </li>
          ))}
        </ul>
      </main>

      <footer>
        <p>網站目前還沒有放入資料。模組上線時會列出資料的提供機關、資料期間與授權。</p>
      </footer>
    </div>
  )
}
