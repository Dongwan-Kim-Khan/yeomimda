-- 사이트에 남는 것 전부. 날짜(한국 시간)와 검색어뿐이고, 누가 쳤는지 알 수 있는 칸은 없다.
-- 만들기: npx wrangler d1 execute <데이터베이스> --remote --file functions/schema.sql   (Pages 프로젝트에는 DB 라는 이름으로 묶는다)

-- 찾은 말. found: 3 이름이 맞는 카드 있음 · 2 낱말이 맞는 카드 있음 · 1 비슷한 것만 · 0 없음
CREATE TABLE IF NOT EXISTS seen (day TEXT NOT NULL, q TEXT NOT NULL, found INTEGER NOT NULL, lang TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 1, PRIMARY KEY (day, q, found, lang)) WITHOUT ROWID;
-- 그 말로 찾고 나서 연 카드와, 그 카드가 결과에서 몇 번째였는지(가장 앞이 0)
CREATE TABLE IF NOT EXISTS pick (day TEXT NOT NULL, q TEXT NOT NULL, id TEXT NOT NULL, rank INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 1, PRIMARY KEY (day, q, id)) WITHOUT ROWID;
-- '넣어 달라고 하기'를 누른 말. k 는 띄어쓰기를 없앤 것이라 '몰 루'와 '몰루'가 한 줄이 된다
CREATE TABLE IF NOT EXISTS ask (k TEXT PRIMARY KEY, q TEXT NOT NULL, lang TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 1, first TEXT NOT NULL, last TEXT NOT NULL) WITHOUT ROWID;
-- 부탁하면서 덧붙인 말(어디서 봤는지)
CREATE TABLE IF NOT EXISTS ask_note (id INTEGER PRIMARY KEY, k TEXT NOT NULL, note TEXT NOT NULL, day TEXT NOT NULL);
