export type Source = {
  name: string
  agency: string
  period: string
  license: string
  url: string
}

export function Sources({ sources }: { sources: Source[] }) {
  return (
    <>
      <h2>資料來源</h2>
      <div className="table-scroll">
        <table className="sources">
          <thead>
            <tr>
              <th scope="col">資料</th>
              <th scope="col">提供機關</th>
              <th scope="col">資料期間</th>
              <th scope="col">授權</th>
            </tr>
          </thead>
          <tbody>
            {sources.map((source) => (
              <tr key={source.name}>
                <th scope="row">
                  <a href={source.url}>{source.name}</a>
                </th>
                <td data-label="提供機關">{source.agency}</td>
                <td data-label="資料期間">{source.period}</td>
                <td data-label="授權">{source.license}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
