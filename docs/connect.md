# 다른 것과 잇기

잇는 길은 셋이다. 가까운 것부터 쓴다.

| 묻는 쪽 | 길 | 필요한 것 |
|---|---|---|
| 이 폴더에서 연 에이전트 | 파일을 직접 읽는다 | 없음 |
| 다른 폴더나 다른 기기의 에이전트 | MCP (`kb.py mcp`, `kb.py serve`) | Python 3.9 이상 |
| 에이전트가 아닌 프로그램 | HTTP (`kb.py serve`) | Python 3.9 이상 |

## 1. 이 폴더에서 여는 에이전트

**Claude Code.** 폴더에서 열면 `CLAUDE.md`가 `AGENTS.md`를 불러온다. 스킬은 `.claude/skills/`에서 읽는다.

**Hermes.** 폴더에서 열면 `AGENTS.md`를 읽는다. 이 레포의 스킬을 쓰려면 한 번 허락한다. `.agents/skills`가
`.claude/skills`를 가리키는 링크라서 같은 스킬 넷이 잡힌다.

```bash
hermes skills trust
```

**Codex와 그 밖의 에이전트.** `AGENTS.md`를 읽는 에이전트면 된다. 스킬을 자동으로 잡지 못해도 `AGENTS.md`의 "절차" 표가
가리키는 스킬 파일을 읽고 따른다.

Windows에서 `.agents/skills` 링크가 풀리지 않으면 `.claude/skills` 폴더를 `.agents/skills`로 복사한다.

## 2. MCP로 묻기

다른 프로젝트에서 일하는 에이전트가 이 지식 베이스를 참고하게 할 때 쓴다. 쓰는 에이전트에 맞는 줄 하나를 친다.

```bash
claude mcp add kb -- python3 /절대/경로/kb.py mcp
codex mcp add kb -- python3 /절대/경로/kb.py mcp
hermes mcp add kb --command python3 --args /절대/경로/kb.py mcp
```

`claude mcp add`는 그 명령을 친 프로젝트 폴더에만 등록한다. 어느 폴더에서나 쓰려면 `--scope user`를 붙인다.

| 도구 | 하는 일 |
|---|---|
| `kb_search` | 찾는다. 결과마다 층(써 본 노트, 안 써 본 노트, 위키)과 요약, 엇갈림 여부가 붙는다 |
| `kb_get` | `kb_search`가 준 id의 쪽 하나를 읽는다 |

- 기본으로 `notes/`와 `wiki/`만 보인다. `--expose sources,outputs`를 붙이면 원천 정리본과 결과물도 보인다.
- `sources/confidential/`, 모든 `raw/`, `me/`, `inbox/`는 어떤 설정으로도 보이지 않는다.
- `notes/`와 `wiki/`에 적힌 글은 그대로 보인다. 비공개 내용을 노트에 옮겨 적었다면 그것도 나간다.
- `--capture`를 붙이면 `kb_capture` 도구가 생긴다. 글 하나를 `inbox/confidential/`에 떨어뜨리고, 보내는 쪽이 비공개가
  아니라고 밝힌 글만 `inbox/`에 둔다. 다음 `kb-in`이 다른 원천과 똑같이 다룬다.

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
codex mcp add kb --url http://127.0.0.1:8765/mcp
hermes mcp add kb --url http://127.0.0.1:8765/mcp
```

- 기본은 이 기기 안(`127.0.0.1`)에서만 열린다. 토큰 없이 열면 `localhost`나 `127.0.0.1`이 아닌 이름으로 들어온 요청을
  받지 않는다.
- 다른 기기에서 닿게 하려면 `KB_TOKEN` 환경변수로 토큰을 정하고 `--host 0.0.0.0`으로 연다. 토큰 없이는 열리지 않는다.
  요청은 `Authorization: Bearer <토큰>`을 붙인다. Claude Code는 `--header "Authorization: Bearer <토큰>"`, Codex는
  `--bearer-token-env-var KB_TOKEN`으로 붙인다.
- HTTPS는 하지 않는다. 인터넷에 내놓을 때는 HTTPS를 맡는 프록시 뒤에 둔다.
- 브라우저의 스크립트가 직접 부를 때는 허락할 출처를 `KB_ALLOWED_ORIGINS`에 쉼표로 적는다.

## 4. 예약해서 사람 없이 돌리기

`kb-in`은 묻지 않고 끝까지 가도록 썼다. 운영체제의 예약 기능(cron, launchd, 작업 스케줄러)에 하루 한 번 건다.
예약에 거는 것은 `kb-in` 하나다. 예약 기능은 어느 폴더에서 돌지도, `claude`가 어디 있는지도 모르니 `cd`로 폴더를
정하고 `claude`는 전체 경로(`which claude`가 알려 준다)로 적는다. cron이라면 이런 줄이 된다.

```bash
0 7 * * * cd /절대/경로/my-kb && /절대/경로/claude -p "/kb-in" --model sonnet --permission-mode manual --allowedTools "Read" "Write" "Edit" "Glob" "Grep" "Bash(python3 kb.py:*)" "Bash(git status:*)" "Bash(git add:*)" "Bash(git commit:*)" "Bash(git rm wiki/*)" >> "$HOME/kb-in.log" 2>&1
```

- **허락하는 것.** 셸 명령은 `python3 kb.py`와 git 넷이다. `inbox/`를 비우는 일은 `kb.py file`이 하므로 `mv`와
  `rm`을 허락하지 않아도 된다.
- **`--permission-mode manual`은 빼지 않는다.** 이 목록은 이 권한 모드에서만 울타리가 된다. 기본 권한 모드를 `auto`나
  `bypassPermissions`로 바꿔 둔 기기에서 이 옵션 없이 돌리면 목록 밖의 명령도 돈다.
- **`git rm wiki/*`.** 겹친 위키 쪽을 합친 뒤 없어지는 쪽을 지우는 데 쓴다. 명령의 앞머리만 보므로 `wiki/` 경로 뒤에
  다른 경로를 덧붙인 명령까지 막지는 못한다. 지운 것은 `git log --diff-filter=D --name-only`로 본다. 합치기를 사람
  손에만 두려면 이 항목을 뺀다.
- **노트는 고치지 않는다.** 성과 표처럼 결과물 이름이 적힌 파일을 넣으면 그 결과물의 `result` 한 줄만 채운다.
  노트로 되돌리는 일은 사람이 "결과 나왔어"나 "돌아보자"라고 할 때 한다.
- **보고는 로그로 받는다.** 위 줄의 `>> "$HOME/kb-in.log"`가 받는다. "사람이 볼 것"(새 엇갈림, 비공개로 돌린 것,
  건너뛴 것)을 가끔 읽는다.
- **끊겨도 다음 실행이 잇는다.** `python3 kb.py check`가 끊긴 자국을 알려 주고 다음 `kb-in`이 거기서부터 한다.
  위키 쪽을 고치던 중에 끊겼다면 그 쪽은 건드리지 않고 보고에 적으니, 사람이 커밋하거나 되돌린다.
- **여러 기기에서 쓴다면** 앞에 `git pull --rebase`를, 뒤에 `git push`를 붙인다. `me/`는 git 밖이라 다른 기기에는
  없으니, 예약은 `me/`가 있는 기기에서만 돌린다.

## 5. 사람이 보는 화면

**Obsidian.** 레포 폴더를 볼트로 연다. `[[링크]]`, 백링크, 속성, 그래프가 그대로 된다. `index.md`를 첫 화면으로 두고,
검색 설정에서 `raw/`를 빼면 깔끔하다. 그래프에 내 자료만 남기려면 그래프 필터에 이 줄을 넣는다.

```text
(path:notes/ OR path:wiki/ OR path:sources/ OR path:outputs/) -path:docs/ -path:raw/
```

그래프 그룹에 `path:notes/ [status:tested]`, `path:notes/`, `path:wiki/`, `path:outputs/`, `path:sources/`를 이 순서로
넣고 색을 하나씩 고르면 써 본 노트, 그 밖의 노트, 위키, 결과물, 원천이 색으로 갈린다.

**GitHub 웹 화면.** `[[ ]]`는 링크로 바뀌지 않지만 읽는 데는 지장이 없다.

## 6. git

- 절차 한 번이 커밋 하나다. 마음에 안 들면 그 커밋을 되돌린다.
- `wiki/`와 `index.md`는 기계가 만든 것이라 충돌이 나면 아무 쪽이나 고른 뒤 `python3 kb.py index`를 돌린다.
  `notes/`의 충돌은 사람이 본다.
- 비공개 폴더와 `me/`는 git 밖이라 이력과 백업이 없다. 따로 백업한다.
- 영상과 음성 같은 큰 원문은 `raw/`에 두어도 git에는 들어가지 않는다(`.gitignore`).

**틀이 새 판이 되면** 틀의 파일만 경로로 가져온다. "Use this template"으로 만든 레포는 틀과 이력이 이어져 있지 않아
`git merge`가 거절된다. 내 것을 먼저 커밋해 두고 아래를 돌린다.

```bash
git remote add template <틀 레포 주소>   # 처음 한 번
git fetch template
git checkout template/main -- kb.py AGENTS.md CLAUDE.md .claude _templates docs
```

달라진 것은 `git diff --cached`로 보고 커밋한 뒤 `python3 kb.py check`를 돌린다. `AGENTS.md`나 스킬을 고쳐 썼다면
이때 다시 맞춘다. 내 자료 폴더와 `README`, `.gitignore`는 가져오지 않는다. 지워 둔 `docs/example/`은 다시 생기니
필요 없으면 다시 지운다.
