# 다른 것과 잇기

잇는 길은 셋이다. 가까운 것부터 쓴다.

| 묻는 쪽 | 길 | 필요한 것 |
|---|---|---|
| 이 폴더에서 연 에이전트 | 파일을 직접 읽는다 | 없음 |
| 다른 폴더나 다른 기기의 에이전트 | MCP (`kb.py mcp`, `kb.py serve`) | Python 3.9 이상 |
| 에이전트가 아닌 프로그램 | HTTP (`kb.py serve`) | Python 3.9 이상 |

채팅은 레포가 하는 것이 아니다. 붙은 에이전트가 사람과 말하고, 레포는 찾기와 읽기를 내준다.

## 1. 이 폴더에서 여는 에이전트

**Claude Code.** 폴더에서 열면 `CLAUDE.md`가 `AGENTS.md`를 불러온다. 스킬은 `.claude/skills/`에서 읽는다.

**Hermes.** 폴더에서 열면 `AGENTS.md`를 읽는다. Hermes는 `.hermes.md`, `AGENTS.md`, `CLAUDE.md` 가운데 먼저 찾은 것
하나만 읽으므로 규칙을 `AGENTS.md`에 모아 두었다. 이 레포의 스킬을 쓰려면 한 번 허락한다.

```bash
hermes skills trust
```

`.agents/skills`가 `.claude/skills`를 가리키는 링크라서 같은 스킬 넷이 그대로 잡힌다.
Hermes에 메신저를 붙여 두었다면 휴대폰에서 같은 지식 베이스와 말할 수 있다. 붙이는 법은 Hermes 문서를 본다.

**Codex와 그 밖의 에이전트.** `AGENTS.md`를 읽는 에이전트면 된다. 스킬을 자동으로 잡지 못해도 `AGENTS.md`의 "절차" 표가
스킬 파일을 가리키므로 그 파일을 읽고 따른다.

Windows에서 `.agents/skills` 링크가 풀리지 않으면 `.claude/skills` 폴더를 `.agents/skills`로 복사한다.

## 2. MCP로 묻기

다른 프로젝트에서 일하는 에이전트가 이 지식 베이스를 참고하게 할 때 쓴다.

```bash
claude mcp add kb -- python3 /절대/경로/kb.py mcp
```

```bash
codex mcp add kb -- python3 /절대/경로/kb.py mcp
```

```bash
hermes mcp add kb --command python3 --args /절대/경로/kb.py mcp
```

`claude mcp add`는 그 명령을 친 프로젝트 폴더에만 등록한다. 묻는 쪽 프로젝트 폴더에서 치거나, 어느 폴더에서나
쓰려면 `--scope user`를 붙인다. Codex와 Hermes는 한 번 등록하면 어디서나 쓴다.

도구는 둘이다.

| 도구 | 하는 일 |
|---|---|
| `kb_search` | 찾는다. 결과마다 층(써 본 노트, 안 써 본 노트, 위키)과 요약, 엇갈림 여부가 붙는다 |
| `kb_get` | `kb_search`가 준 id의 쪽 하나를 읽는다 |

보이는 범위는 이렇게 정해진다.

- 기본으로 `notes/`와 `wiki/`만 보인다.
- `--expose sources,outputs`를 붙이면 원천 정리본과 결과물도 보인다.
- `sources/confidential/`, 모든 `raw/`, `me/`, `inbox/`는 어떤 설정으로도 보이지 않는다.
- `--capture`를 붙이면 `kb_capture` 도구가 생긴다. 글 하나를 `inbox/confidential/`에 떨어뜨린다. 보내는 쪽이
  비공개가 아니라고 밝힌 글만 `inbox/`에 둔다. 위키와 노트를 직접 고치는 길은 없고, 들어온 글은 다음 `kb-in`이
  다른 원천과 똑같이 다룬다.
- `notes/`와 `wiki/`에 적힌 글은 그대로 보인다. 고객 이름 같은 비공개 내용을 노트에 옮겨 적었다면 그것도 나간다.
- 찾기와 읽기 도구는 읽기 전용으로 표시해 두었다. `codex exec`처럼 사람 없이 도는 클라이언트도 승인 없이 부른다.

## 3. HTTP로 묻기

```bash
python3 kb.py serve --port 8765
```

| 주소 | 돌려주는 것 |
|---|---|
| `GET /search?q=첫+5초+훅&limit=5` | 결과 목록(JSON). `tier`, `domain`도 받는다 |
| `GET /get?id=<이름>` | 쪽 하나의 본문(JSON) |
| `POST /mcp` | MCP. 서버 주소만 받는 클라이언트용 |
| `GET /health` | 살아 있는지와 보이는 층 |

MCP 클라이언트를 주소로 붙일 때는 이렇게 한다.

```bash
claude mcp add --transport http kb http://127.0.0.1:8765/mcp
```

```bash
codex mcp add kb --url http://127.0.0.1:8765/mcp
```

```bash
hermes mcp add kb --url http://127.0.0.1:8765/mcp
```

- 기본은 이 기기 안(`127.0.0.1`)에서만 열린다. 토큰 없이 열었을 때는 `localhost`나 `127.0.0.1`이 아닌 이름으로
  들어온 요청을 받지 않는다. 웹 페이지가 내 컴퓨터의 서버를 몰래 읽어 가는 것을 막으려는 것이다.
- 다른 기기에서 닿게 하려면 `KB_TOKEN` 환경변수로 토큰을 정하고 `--host 0.0.0.0`으로 연다.
  토큰 없이는 열리지 않는다. 요청은 `Authorization: Bearer <토큰>`을 붙인다. Claude Code는
  `--header "Authorization: Bearer <토큰>"`, Codex는 `--bearer-token-env-var KB_TOKEN`으로 붙인다.
- 암호화(HTTPS)는 하지 않는다. 인터넷에 내놓을 때는 토큰을 정하고 HTTPS를 맡는 프록시 뒤에 둔다.
- 브라우저의 스크립트가 직접 부르는 경우 허락할 출처를 `KB_ALLOWED_ORIGINS`에 쉼표로 적는다. 적힌 출처만
  답을 읽을 수 있다.
- 요청 하나는 4MB까지 받는다.

### 업무 시스템(ERP 등)과 잇는 세 방향

- **업무 시스템 쪽에서 지식을 묻는다.** 그 시스템의 에이전트나 자동화가 위의 MCP나 HTTP를 부른다. 클라우드에 있는
  에이전트라면 내 컴퓨터를 여는 대신 `notes/`와 `wiki/`만 담은 사본을 작은 서버에 두고 거기서 `kb.py serve`를 돌린다.
  비공개 원천은 그 서버에 아예 없게 된다.
- **이 레포의 에이전트가 업무 데이터를 본다.** 그 시스템이 내주는 MCP 서버를 에이전트에 붙인다. 지식 베이스와는
  별개의 연결이고, 에이전트가 둘을 함께 쓴다.
- **업무 시스템의 글을 지식 베이스에 넣는다.** `inbox/confidential/`에 파일을 떨어뜨리거나 `kb_capture`를 쓴다.

## 4. 예약해서 사람 없이 돌리기

`kb-in`은 묻지 않고 끝까지 가도록 썼다. Claude Code에서는 이렇게 부른다.

```bash
claude -p "/kb-in" --model sonnet --permission-mode manual --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 kb.py:*)" "Bash(git status:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git rm wiki/*)"
```

허락하는 셸 명령은 `python3 kb.py`와 git 넷이다. Claude Code가 원래 묻지 않는 읽기 명령(`ls`, `cat` 등)은
그대로 통한다. `inbox/`를 비우는 일은 `kb.py file`이 한다. 이 명령은 `inbox/`의 파일을 `sources/`의 `raw/`로
옮기고, 글자가 하나도 없는 파일과 이미 들어온 원문의 사본을 `inbox/`에서 지운다. 그 밖의 것은 하지 않는다.

`git rm`은 `wiki/`로 시작하는 경로에만 열어 두었다. 같은 주제의 위키 쪽 둘을 하나로 합친 뒤 없어지는 쪽을
지우는 데 쓴다. `git rm notes/…`나 `git rm -r notes`는 막힌다. `git rm -q wiki/…`처럼 옵션을 붙인 것도 막히므로
`kb-in`은 옵션 없이 쓴다. 다만 이 무늬는 명령의 앞머리만 보기 때문에 `wiki/` 경로 뒤에 다른 경로를 덧붙인
명령까지 막지는 못한다. 지운 것은 git 이력에 남으니, 이상하면
`git log --diff-filter=D --name-only`로 무엇이 지워졌는지 본다. 합치기를 사람 손에만 두려면 이 항목을 뺀다.

`--permission-mode manual`은 빼지 않는다. 이 목록은 이 권한 모드에서만 울타리가 된다. 설정에서 기본 권한 모드를
`auto`나 `bypassPermissions`로 바꿔 둔 기기에서 이 옵션 없이 돌리면 목록 밖의 명령도 돈다(Claude Code 2.1 기준.
옵션 이름이 바뀌었으면 `claude --help`에서 확인한다).

무인 실행이 하지 않는 일도 있다.

- 링크만 적힌 파일의 글을 가져오지 않는다. 웹을 읽는 도구를 허락하지 않았기 때문이다. 링크는 주소만 든
  원천("링크만:")으로 들어가고 위키에는 엮이지 않는다. 글을 엮으려면 저장해서 넣는다.
- 하나뿐인 글을 지우지 못한다. 지우는 것은 셋뿐이다: `inbox/`의 빈 파일, 이미 들어온 원문의 사본, 합쳐서
  없어지는 위키 쪽.
- 노트를 고치지 않는다. 성과 표처럼 결과물 이름이 적힌 파일을 넣어 두면 그 결과물의 `result` 한 줄만 채운다.
  노트로 되돌리는 일은 사람이 "결과 나왔어"나 "돌아보자"라고 할 때 한다.

이 줄을 쓰는 운영체제의 예약 기능(cron, launchd, 작업 스케줄러)에 넣는다. 매일 한 번이면 넉넉하다.
예약에 거는 것은 `kb-in` 하나다. 예약 기능은 어느 폴더에서 돌지도, `claude`가 어디 있는지도 모른다. 그래서 `cd`로
폴더를 정하고 `claude`는 전체 경로로 적는다(`which claude`가 알려 준다). cron이라면 이런 줄이 된다.

```bash
0 7 * * * cd /절대/경로/my-kb && /절대/경로/claude -p "/kb-in" --model sonnet --permission-mode manual --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 kb.py:*)" "Bash(git status:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git rm wiki/*)" >> "$HOME/kb-in.log" 2>&1
```

- **보고는 파일로 받아 둔다.** 보고는 화면에 찍히고 사라진다. 위 줄의 `>> "$HOME/kb-in.log"`가 그것을 받는다. 거기서
  "사람이 볼 것"(새로 생긴 엇갈림, 비공개로 돌린 것, 건너뛴 것)을 가끔 읽는다. 비공개 원천은 git 밖이라, 비공개로만
  들어온 날은 커밋도 남지 않고 이 보고가 유일한 자국이다.
- **끊겨도 다음 실행이 잇는다.** 실행이 중간에 끊기면 원문만 옮겨지고 정리본이 없거나, 정리본이 커밋되지 않은 채
  남는다. `python3 kb.py check`가 그것을 알려 주고 다음 `kb-in`이 거기서부터 잇는다. 끊길 때 위키 쪽을 고치던
  중이었다면 그 쪽만은 건드리지 않고 보고에 적으니, 사람이 그 변경을 커밋하거나 되돌린다.
- **여러 기기에서 쓴다면** 앞에 `git pull --rebase`를, 뒤에 `git push`를 붙인다. `me/`는 기본으로 git 밖이라 다른
  기기에는 없다. `me/domains.md`가 없으면 무엇을 엮을지 정할 기준이 없으니, 예약은 `me/`가 있는 기기에서만 돌린다.

Hermes를 쓴다면 Hermes의 예약 기능(`hermes cron`)에 "kb-in 절차대로 인박스를 정리해 줘"를 걸어 둔다.
Hermes 예약으로 돌려 보지는 않았다.

위 두 줄에는 시험한 중간 등급 모델(`--model sonnet`)을 적어 두었다. 빼면 그 기기의 기본 모델로 돌고, 기본이 큰
모델이면 값이 두 배쯤 든다.

## 5. 사람이 보는 화면

- **Obsidian.** 레포 폴더를 볼트로 연다. `[[링크]]`, 백링크, 속성, 그래프가 그대로 된다. `index.md`를 첫 화면으로
  두고, 검색 설정에서 `raw/`를 빼면 깔끔하다. 그래프에는 틀의 문서도 섞여 나온다. 그래프 설정의 필터에 아래 한 줄을
  넣으면 내 자료만 남는다.

  ```text
  (path:notes/ OR path:wiki/ OR path:sources/ OR path:outputs/) -path:docs/ -path:raw/
  ```

  같은 설정의 그룹에 아래 다섯을 이 순서로 넣고 색을 하나씩 고르면 층이 색으로 갈린다. 위에 적은 것이 먼저 먹는다.

  | 그룹에 넣는 말 | 색이 뜻하는 것 |
  |---|---|
  | `path:notes/ [status:tested]` | 써 본 노트 |
  | `path:notes/` | 그 밖의 노트 |
  | `path:wiki/` | 위키 |
  | `path:outputs/` | 결과물 |
  | `path:sources/` | 원천 |

  결과물은 `uses`의 링크로 쓴 노트와 이어진다. 선이 하나도 없는 원천은 아직 위키에 엮이지 않은 것이다.
- **GitHub 웹 화면.** 마크다운은 잘 보이지만 `[[ ]]`는 링크로 바뀌지 않는다. 읽는 데는 지장이 없다.
- **웹 사이트로 내보내기.** Obsidian 식 링크를 이해하는 정적 사이트 도구를 쓰면 된다. 이 틀에서 시험하지는 않았다.

## 6. git

- 절차 한 번이 커밋 하나다. 사람과 함께 한 것도 그렇다. 마음에 안 들면 그 커밋을 되돌린다.
- `wiki/`와 `index.md`는 기계가 만든 것이라 충돌이 나면 아무 쪽이나 고른 뒤 `python3 kb.py index`를 돌리거나
  "이 주제 다시 엮어 줘"라고 하면 된다. `notes/`의 충돌은 사람이 본다.
- 비공개 폴더와 `me/`는 기본으로 git 밖이다. 레포를 공개해도 따라 올라가지 않는 대신 이력과 백업이 없으므로 따로
  백업한다. 원격 저장소가 비공개라면 `.gitignore`에서 해당 줄을 지워 git에 넣을 수 있다.
- 영상과 음성 같은 큰 원문은 `raw/`에 두어도 git에는 들어가지 않는다(`.gitignore`).

**틀이 새 판이 되면** 틀의 파일만 경로로 가져온다. "Use this template"으로 만든 레포는 틀과 이력이 이어져 있지 않아
`git merge`가 거절된다. 내 것을 먼저 커밋해 두고 아래를 돌린다. `git clone`으로 받은 레포에서도 같다.

```bash
git remote add template <틀 레포 주소>   # 처음 한 번
git fetch template
git checkout template/main -- kb.py AGENTS.md CLAUDE.md .claude _templates docs
```

- 여기 적은 파일과 폴더는 틀의 것으로 덮어쓰인다. `git diff --cached`로 달라진 것을 보고 커밋한 뒤
  `python3 kb.py check`를 돌린다. `AGENTS.md`나 스킬을 고쳐 썼다면 이때 다시 맞춘다.
- `inbox/`, `sources/`, `wiki/`, `notes/`, `outputs/`, `me/`는 건드리지 않는다. `README`와 `.gitignore`도 가져오지
  않는다. 내 것으로 고쳐 썼을 수 있어서다. 틀의 `.gitignore`와 달라진 데는 `git diff template/main -- .gitignore`로 본다.
- 지워 둔 `docs/example/`은 다시 생긴다. 필요 없으면 다시 지운다. 틀에서 없어진 파일은 내 레포에 그대로 남는다.

## 7. 검색이 모자랄 때

`kb.py search`는 낱말이 맞아야 걸린다. 원천이 수천 건을 넘거나 뜻으로 찾는 검색이 필요해지면 키워드와 임베딩을
함께 쓰는 로컬 검색 엔진을 붙인다. 붙일 때 지킬 것은 둘이다.

- `notes/`와 `wiki/`만 등록한다. `sources/confidential/`과 `raw/`는 등록하지 않는다.
- 한국어가 많으면 다국어 임베딩 모델을 쓴다.

검색 엔진을 붙여 시험해 보지는 않았다. 파일과 frontmatter는 그대로 두므로 붙였다 떼어도 잃는 것이 없다.
