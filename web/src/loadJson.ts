/** 讀網站的資料檔，path 從 data/ 底下開始寫 */
export async function loadJson<T>(path: string): Promise<T> {
  const response = await fetch(`${import.meta.env.BASE_URL}data/${path}`)
  if (!response.ok) throw new Error(`讀不到 ${path}（${response.status}）`)
  return (await response.json()) as T
}
