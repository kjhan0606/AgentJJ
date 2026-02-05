# AgentJJ - 완벽한 사용자 매뉴얼

## 목차
1. [소개](#소개)
2. [시스템 요구사항](#시스템-요구사항)
3. [설치](#설치)
4. [설정](#설정)
5. [실행 방법](#실행-방법)
6. [사용자 인터페이스](#사용자-인터페이스)
7. [핵심 기능](#핵심-기능)
8. [프로바이더 설정](#프로바이더-설정)
9. [워크플로우](#워크플로우)
10. [고급 기능](#고급-기능)
11. [문제 해결](#문제-해결)
12. [FAQ](#faq)
13. [API 레퍼런스](#api-레퍼런스)

---

## 소개

### AgentJJ란?

AgentJJ는 AI 기반 소프트웨어 개발 오케스트레이터입니다. **Auditor(감독자)**와 **Developer(개발자)** 두 AI 에이전트가 협업하여 복잡한 개발 작업을 자동으로 수행합니다.

### 아키텍처

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  Commander  │ ───> │   Auditor    │ ───> │  Developer  │
│  (사용자)   │      │ (플래너 AI)  │      │ (실행 AI)   │
└─────────────┘      └──────────────┘      └─────────────┘
                           │                      │
                           │                      │
                        Planning              Execution
                     (Gemini/Claude)      (Claude Code CLI)
```

### 주요 특징

- 🎯 **자연어 기반 작업 지시**: 복잡한 개발 작업을 자연어로 요청
- 🔍 **AI 감독자**: 작업을 분석하고 실행 계획 생성
- 🛠 **AI 개발자**: 계획을 실제 코드로 실행
- 📊 **실시간 모니터링**: 각 단계의 진행 상황 실시간 확인
- 💾 **히스토리 관리**: 모든 작업 이력 자동 저장
- 🔄 **다중 프로바이더**: Gemini, Claude, OpenAI, Ollama 지원
- ⏸ **중단/재개**: 작업 중단 후 이어서 실행 가능

---

## 시스템 요구사항

### 필수 요구사항

| 항목 | 요구사항 |
|------|----------|
| OS | Linux (Rocky Linux 9.6+, Ubuntu 20.04+, etc.) |
| Python | 3.10 이상 |
| RAM | 최소 2GB (권장 4GB) |
| Disk | 최소 1GB 여유 공간 |
| Network | 인터넷 연결 (API 호출용) |

### 웹 모드 (권장)

- 브라우저: Chrome, Firefox, Safari, Edge (최신 버전)
- SSH 포트 포워딩 지원

### Standalone 데스크톱 모드

**패키지 요구사항 (Rocky Linux 9):**
```bash
sudo dnf install -y \
    libglvnd-gles \
    libglvnd-opengl \
    vulkan-loader \
    mesa-vulkan-drivers \
    zenity
```

**제한사항:**
- SSH X11 포워딩으로는 렌더링 불가 (OpenGL 가속 필요)
- 로컬 물리 서버(모니터 직접 연결)에서만 권장

---

## 설치

### 1. 저장소 클론 또는 다운로드

```bash
cd /home/kjhan/BACKUP
git clone <repository_url> mkAgent
cd mkAgent
```

### 2. Python 의존성 설치

```bash
# 가상환경 생성 (선택사항)
python3 -m venv venv
source venv/bin/activate

# 의존성 설치
pip install -r requirements.txt

# 주요 패키지
pip install flet anthropic google-generativeai openai
```

### 3. Claude Code CLI 설치

```bash
# Claude Code CLI가 이미 설치되어 있는지 확인
claude --version

# 설치되어 있지 않다면
curl -fsSL https://raw.githubusercontent.com/anthropics/claude-code/main/install.sh | bash
```

### 4. 디렉토리 구조 확인

```
mkAgent/
├── agentjj-flet/           # Flet UI 앱
│   ├── main.py             # 메인 애플리케이션
│   ├── data/               # 데이터 저장소
│   │   ├── settings.json   # 사용자 설정
│   │   └── history.json    # 작업 히스토리
│   └── run_desktop.sh      # Standalone 실행 스크립트
├── src/
│   └── agentjj/
│       ├── services/
│       │   ├── planning_service.py      # 플래닝 서비스
│       │   ├── claude_service.py        # Claude 실행 서비스
│       │   └── providers/               # AI 프로바이더들
│       │       ├── gemini.py
│       │       ├── anthropic.py
│       │       ├── openai.py
│       │       └── ollama.py
│       └── models/
│           └── goal.py                  # 데이터 모델
└── MANUAL.md               # 이 문서
```

---

## 설정

### API 키 설정

AgentJJ는 외부 AI 서비스 API를 사용합니다. 사용하려는 프로바이더의 API 키를 설정해야 합니다.

#### 1. Gemini (Google)

```bash
export GOOGLE_API_KEY="your-google-api-key"
# 또는
export GEMINI_API_KEY="your-gemini-api-key"
```

**API 키 발급:**
1. https://makersuite.google.com/app/apikey 접속
2. "Create API Key" 클릭
3. 생성된 키 복사

#### 2. Anthropic Claude

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

**API 키 발급:**
1. https://console.anthropic.com 접속
2. Settings → API Keys
3. "Create Key" 클릭

#### 3. OpenAI

```bash
export OPENAI_API_KEY="sk-..."
```

**API 키 발급:**
1. https://platform.openai.com/api-keys 접속
2. "Create new secret key" 클릭

#### 4. Ollama (로컬)

```bash
# Ollama 설치 (sudo 권한 필요)
curl -fsSL https://ollama.com/install.sh | sh

# 모델 다운로드
ollama pull llama3.2
```

### 환경변수 영구 설정

```bash
# ~/.bashrc에 추가
echo 'export ANTHROPIC_API_KEY="sk-ant-..."' >> ~/.bashrc
echo 'export GOOGLE_API_KEY="your-key"' >> ~/.bashrc
source ~/.bashrc
```

### 초기 설정 파일

앱을 처음 실행하면 `agentjj-flet/data/settings.json`이 생성됩니다:

```json
{
  "theme": "dark",
  "provider": "gemini",
  "working_directory": "/home/kjhan/BACKUP/mkAgent"
}
```

---

## 실행 방법

### 웹 모드 (권장)

#### 로컬 실행
```bash
cd /home/kjhan/BACKUP/mkAgent/agentjj-flet
python main.py --mode web
```

브라우저에서 http://127.0.0.1:8888/ 접속

#### 원격 SSH 접속
```bash
# 로컬 컴퓨터에서
ssh -L 8888:localhost:8888 user@server

# 서버에서 앱 실행
cd /home/kjhan/BACKUP/mkAgent/agentjj-flet
python main.py --mode web
```

로컬 브라우저에서 http://localhost:8888/ 접속

#### 포트/호스트 변경
```bash
# 다른 포트 사용
python main.py --mode web --port 9090

# 외부 접속 허용 (보안 주의!)
python main.py --mode web --host 0.0.0.0 --port 8888
```

### Standalone 데스크톱 모드

```bash
cd /home/kjhan/BACKUP/mkAgent/agentjj-flet
./run_desktop.sh
```

또는

```bash
python main.py --mode desktop
```

**주의:** X11 DISPLAY가 설정되어 있어야 합니다.

### 백그라운드 실행

```bash
# nohup으로 백그라운드 실행
nohup python main.py --mode web > /tmp/agentjj.log 2>&1 &

# 프로세스 확인
ps aux | grep "python main.py"

# 종료
pkill -f "python main.py"
```

---

## 사용자 인터페이스

### 레이아웃 구조

```
┌─────────────────────────────────────────────────────────────┐
│  AgentJJ  |  Provider: 🔷 Gemini  |  Theme: 🌙            │ ← Titlebar
├──────┬──────────────┬──────────────────┬────────────────────┤
│ Side │  📋 Commander │  🔍 Auditor     │  🛠 Developer      │
│ bar  │              │                  │                    │
│      │  ┌─────────┐ │  ┌─────────────┐│  ┌───────────────┐│
│ 🎯   │  │Goal     │ │  │Gemini Output││  │Claude Output  ││
│ 📜   │  │Input    │ │  │             ││  │               ││
│ 📊   │  └─────────┘ │  │             ││  │               ││
│      │              │  │             ││  │               ││
│ 🔄   │  ┌─────────┐ │  │             ││  │               ││
│ 🎨   │  │Plan     │ │  │             ││  │               ││
│ 📁   │  │Execution│ │  │             ││  │               ││
│      │  └─────────┘ │  └─────────────┘│  └───────────────┘│
├──────┴──────────────┴──────────────────┴────────────────────┤
│  ● Gemini Connected  ● Claude Ready  📂 /home/kjhan/...    │ ← Statusbar
└─────────────────────────────────────────────────────────────┘
```

### 패널 설명

#### 1. Sidebar (사이드바)

**Navigation (네비게이션)**
- 🎯 **Goals**: 목표 입력 및 플랜 생성 화면
- 📜 **History**: 과거 작업 이력 조회
- 📊 **Statistics**: 통계 (향후 구현 예정)

**Settings (설정)**
- 🔄 **Provider**: AI 프로바이더 선택
- 🎨 **Theme**: 다크/라이트 테마 전환
- 📁 **Directory**: 작업 디렉토리 설정

#### 2. Commander 패널 (사용자 입력)

**Goal Card (목표 입력)**
- **Goal Title**: 작업 제목 (간단 명확)
- **Description**: 상세 설명
- **Attachments**: 파일 첨부 (📎 Add File)
- **Gemini Features**:
  - ⚡ Code Execution: 코드 실행 가능
  - 🔍 Google Search: 검색 결과 활용

**Execution Card (실행 제어)**
- 플랜 단계(Phase) 목록
- 진행 상황 바
- 제어 버튼:
  - ⏹ **Stop**: 즉시 중지
  - ▶ **Resume**: 재개
  - ▶ **Execute**: 실행
  - ✓ **Approve**: 승인
  - ✕ **Cancel**: 취소

#### 3. Auditor 패널 (감독자 출력)

프로바이더(Gemini/Claude/OpenAI)가 생성한 계획과 분석 결과를 실시간으로 표시합니다.

**표시 정보:**
- 플랜 생성 진행 상황
- 각 Phase 및 Step 설명
- 실행 지침

**아이콘:**
- 📋 복사: 출력 내용 클립보드 복사
- 🗑 삭제: 출력 내용 지우기

#### 4. Developer 패널 (개발자 출력)

Claude Code CLI가 실제 작업을 수행하는 과정을 실시간으로 표시합니다.

**표시 정보:**
- 파일 생성/수정 내역
- 명령 실행 결과
- 에러 메시지

---

## 핵심 기능

### 1. 플랜 생성 (Planning)

#### 프로세스
1. Commander 패널에서 Goal Title/Description 입력
2. "Create Plan" 버튼 클릭
3. Auditor(AI 프로바이더)가 실행 계획 생성
4. Execution Card에 Phase/Step 목록 표시

#### 입력 예시

**Goal Title:**
```
웹 크롤러 개발
```

**Description:**
```
Python으로 뉴스 사이트를 크롤링하는 스크립트를 만들어주세요.
- BeautifulSoup 사용
- 최신 기사 10개 제목과 링크 추출
- CSV 파일로 저장
- /tmp/news_crawler.py 경로에 생성
```

#### 생성된 플랜 구조

```
Phase 1: 환경 설정
  Step 1: 필요한 패키지 설치 확인
  Step 2: 작업 디렉토리 생성

Phase 2: 크롤러 스크립트 작성
  Step 1: BeautifulSoup로 HTML 파싱 코드 작성
  Step 2: 데이터 추출 로직 구현
  Step 3: CSV 저장 기능 추가

Phase 3: 테스트 및 검증
  Step 1: 스크립트 실행 테스트
  Step 2: 결과 파일 확인
```

### 2. 플랜 승인 (Approval)

생성된 플랜을 검토 후 승인해야 실행 가능합니다.

```
1. Execution Card에서 플랜 내용 확인
2. "✓ Approve" 버튼 클릭
3. "Plan approved! Click 'Execute' to start." 메시지 확인
```

### 3. 실행 (Execution)

#### 일반 실행
```
1. "▶ Execute" 버튼 클릭
2. Developer 패널에서 실시간 진행 상황 확인
3. 각 Step 완료 시 ✓ 표시
4. 모든 Phase 완료 시 히스토리에 자동 저장
```

#### 중지 및 재개
```
실행 중 "⏹ Stop" 버튼 클릭
→ 현재 Phase/Step에서 즉시 중지

"▶ Resume" 버튼 클릭
→ 중단된 지점부터 이어서 실행
```

### 4. 파일 첨부

Auditor가 참고할 파일을 첨부할 수 있습니다.

```
1. Commander 패널 → "📎 Add File" 클릭
2. 파일 선택 (지원: py, js, ts, json, txt, md, csv, yaml, png, jpg, pdf)
3. 첨부된 파일 목록 확인
4. "Create Plan" 실행 시 자동으로 전송
```

**활용 예시:**
- 기존 코드 파일 첨부 → "이 코드를 리팩토링해주세요"
- 설계 문서 첨부 → "이 명세에 맞게 구현해주세요"
- 에러 로그 첨부 → "이 에러를 수정해주세요"

### 5. Gemini 고급 기능

#### Code Execution (코드 실행)
```
토글 ON 시 Gemini가 Python 코드를 직접 실행하여 결과 확인 가능
```

**사용 예시:**
- "1부터 100까지 소수를 구해서 리스트로 만들어줘"
- "이 데이터의 통계를 계산해줘"

#### Google Search (검색)
```
토글 ON 시 Gemini가 최신 정보를 검색하여 답변에 활용
```

**사용 예시:**
- "최신 Python 보안 취약점을 조사해서 보고서 작성해줘"
- "2025년 기준 FastAPI vs Flask 비교 분석해줘"

### 6. 히스토리 관리

```
1. Sidebar → "📜 History" 클릭
2. 과거 작업 목록 확인
3. 각 항목 클릭 → 상세 내용 보기
4. 검색 및 필터링 (향후 구현)
```

**저장 정보:**
- 작업 제목 및 설명
- 사용된 프로바이더
- 실행 시간
- 완료/실패 상태
- 플랜 요약

---

## 프로바이더 설정

### 프로바이더 전환

```
1. Titlebar 프로바이더 이름 클릭
   또는
   Sidebar → "🔄 Provider" 클릭

2. 사용 가능한 프로바이더 목록 확인
   - ● Connected: API 키 설정됨, 즉시 사용 가능
   - ○ Available: API 키 필요
   - ✕ API Key Required: 키 미설정

3. 원하는 프로바이더 선택
```

### 프로바이더 비교

| 프로바이더 | 장점 | 단점 | 추천 용도 |
|-----------|------|------|----------|
| **🔷 Gemini** | • 무료 할당량 큼<br>• Google Search 통합<br>• 빠른 응답 | • 한글 지원 보통<br>• 가끔 불안정 | 일반 개발 작업 |
| **🟠 Claude** | • 긴 컨텍스트<br>• 정확한 코드 생성<br>• 한글 우수 | • 유료<br>• 속도 보통 | 복잡한 리팩토링,<br>아키텍처 설계 |
| **🟢 OpenAI** | • 안정적<br>• 풍부한 생태계 | • 유료<br>• 토큰 제한 | 일반 용도 |
| **🏠 Ollama** | • 완전 무료<br>• 인터넷 불필요<br>• 데이터 프라이버시 | • 설치 필요<br>• 느림<br>• 품질 낮음 | 오프라인,<br>민감한 작업 |

### 권장 설정

**개발 초기 단계 (기획/설계):**
```
Auditor: Anthropic Claude (Sonnet 4.5)
→ 정확한 요구사항 분석 및 설계
```

**반복 작업 (구현/디버깅):**
```
Auditor: Google Gemini (2.0 Flash)
→ 빠른 응답, 비용 절감
```

**고품질 요구 (중요 기능):**
```
Auditor: Anthropic Claude (Opus 4.5)
→ 최고 품질 플랜 생성
```

---

## 워크플로우

### 기본 워크플로우

```
┌─────────────┐
│ 1. 목표설정  │  Goal Title/Description 입력
└──────┬──────┘
       ↓
┌─────────────┐
│ 2. 플랜생성  │  Create Plan (Auditor가 분석)
└──────┬──────┘
       ↓
┌─────────────┐
│ 3. 플랜검토  │  Phase/Step 확인
└──────┬──────┘
       ↓
┌─────────────┐
│ 4. 승인     │  Approve 버튼 클릭
└──────┬──────┘
       ↓
┌─────────────┐
│ 5. 실행     │  Execute (Developer가 구현)
└──────┬──────┘
       ↓
┌─────────────┐
│ 6. 완료확인  │  결과 검증
└─────────────┘
```

### 실전 예시: REST API 개발

#### Step 1: 목표 입력
```
Goal: FastAPI REST API 개발
Description:
사용자 CRUD REST API를 FastAPI로 구현해주세요.
- SQLite 데이터베이스 사용
- User 모델: id, name, email, created_at
- 엔드포인트: GET /users, POST /users, PUT /users/{id}, DELETE /users/{id}
- Pydantic 스키마 정의
- /tmp/fastapi_crud.py 파일로 저장
```

#### Step 2: 플랜 생성 결과
```
Phase 1: 환경 준비
  ✓ FastAPI 및 SQLAlchemy 설치 확인
  ✓ 작업 디렉토리 설정

Phase 2: 데이터베이스 모델 정의
  ✓ SQLAlchemy User 모델 작성
  ✓ 데이터베이스 연결 설정

Phase 3: API 엔드포인트 구현
  ✓ GET /users (전체 조회)
  ✓ POST /users (생성)
  ✓ PUT /users/{id} (수정)
  ✓ DELETE /users/{id} (삭제)

Phase 4: 테스트 및 검증
  ✓ 서버 실행
  ✓ 각 엔드포인트 테스트
```

#### Step 3: 실행
```
Developer 패널 출력:
> 파일 생성: /tmp/fastapi_crud.py
> FastAPI 앱 구조 작성 완료
> SQLAlchemy 모델 정의 완료
> CRUD 엔드포인트 구현 완료
> 테스트용 샘플 데이터 추가
✓ 모든 단계 완료!

실행 방법:
uvicorn fastapi_crud:app --reload
```

### 고급 워크플로우: 반복 개선

```
1. 초기 구현
   Goal: "간단한 TODO 앱 만들기"
   → 기본 기능 구현

2. 기능 추가
   Goal: "TODO 앱에 카테고리 기능 추가"
   파일 첨부: todo_app.py
   → 기존 코드 수정

3. 리팩토링
   Goal: "TODO 앱 코드를 클래스 기반으로 리팩토링"
   파일 첨부: todo_app_v2.py
   → 구조 개선

4. 테스트 추가
   Goal: "TODO 앱에 pytest 테스트 케이스 작성"
   파일 첨부: todo_app_v3.py
   → 테스트 코드 생성
```

---

## 고급 기능

### 1. 작업 디렉토리 변경

Claude가 파일을 생성/수정할 디렉토리를 지정합니다.

```
1. Sidebar → "📁 Directory" 클릭
2. 원하는 경로 입력 (예: /home/user/projects/myapp)
3. "Save" 클릭
4. 상태바에서 변경된 경로 확인
```

**주의사항:**
- 쓰기 권한이 있는 디렉토리여야 함
- 상대 경로보다 절대 경로 권장

### 2. 테마 커스터마이징

```
Sidebar → "🎨 Theme" 클릭
→ Dark ⇄ Light 토글

또는 설정 파일 직접 수정:
agentjj-flet/data/settings.json
{
  "theme": "light"  // "dark" 또는 "light"
}
```

### 3. 다중 Phase 병렬 검토

플랜이 여러 Phase로 나뉘어 있을 때, 각 Phase를 사전 검토할 수 있습니다.

```
Execution Card에서:
Phase 1: 데이터베이스 설정 ← 클릭하면 상세 Steps 표시
  Step 1.1: PostgreSQL 연결 설정
  Step 1.2: 테이블 스키마 정의
  ...

Phase 2: API 엔드포인트 구현
  ...
```

### 4. 부분 실행 (Resume 활용)

특정 Phase만 다시 실행하고 싶을 때:

```
1. 원하는 Phase의 Step들을 수동으로 PENDING 상태로 변경 (향후 UI 추가 예정)
2. "▶ Resume" 클릭
3. 해당 Phase부터 재실행
```

### 5. 출력 관리

#### Claude 출력만 복사
```
Developer 패널 → 📋 아이콘 클릭
→ Claude 출력 내용이 클립보드에 복사됨
```

#### Auditor 출력만 복사
```
Auditor 패널 → 📋 아이콘 클릭
→ 프로바이더 출력 내용이 클립보드에 복사됨
```

#### 출력 초기화
```
각 패널 → 🗑 아이콘 클릭
→ 해당 패널 출력 내용 삭제
```

---

## 문제 해결

### 일반적인 문제

#### 1. "Planning service not initialized!"

**원인:** API 키가 설정되지 않음

**해결:**
```bash
export GOOGLE_API_KEY="your-key"
# 또는
export ANTHROPIC_API_KEY="your-key"

# 앱 재시작
```

#### 2. "No plan or Claude service!"

**원인:** Claude Code CLI가 설치되지 않음

**해결:**
```bash
# Claude 설치 확인
claude --version

# 미설치 시
curl -fsSL https://raw.githubusercontent.com/anthropics/claude-code/main/install.sh | bash
```

#### 3. 웹 페이지가 로드되지 않음

**원인:** 포트 충돌

**해결:**
```bash
# 포트 사용 프로세스 확인
lsof -i :8888

# 프로세스 종료
fuser -k 8888/tcp

# 다른 포트로 재시작
python main.py --mode web --port 9090
```

#### 4. "Model: claude-xxx not found"

**원인:** 구버전 모델명 사용

**해결:**
이미 최신 모델로 업데이트됨:
- `claude-sonnet-4-5-20250929`
- `claude-haiku-4-5-20251001`
- `claude-opus-4-5-20251101`

#### 5. 플랜이 생성되지 않음

**원인:** API 할당량 초과 또는 네트워크 오류

**해결:**
```
1. Developer 패널에서 에러 메시지 확인
2. API 키 할당량 확인 (프로바이더 콘솔)
3. 다른 프로바이더로 전환
4. 인터넷 연결 확인
```

### Standalone 데스크톱 모드 문제

#### 검은 화면만 표시

**원인:** OpenGL 렌더링 실패

**해결:**
```bash
# 소프트웨어 렌더링 강제
export LIBGL_ALWAYS_SOFTWARE=1
export GALLIUM_DRIVER=llvmpipe
python main.py --mode desktop

# 또는 제공된 스크립트 사용
./run_desktop.sh
```

**근본 해결:**
- SSH X11 포워딩으로는 제한적
- 로컬 물리 서버에서 직접 실행 권장
- 웹 모드 사용 (대부분의 경우 더 나음)

#### "Failed to create OpenGL context"

**원인:** 필수 라이브러리 미설치

**해결:**
```bash
sudo dnf install -y \
    libglvnd-gles \
    libglvnd-opengl \
    vulkan-loader \
    mesa-vulkan-drivers

# 설치 확인
ldconfig -p | grep -E "libGLESv2|libvulkan"
```

### 성능 문제

#### 플랜 생성이 너무 느림

**해결:**
1. 더 빠른 프로바이더로 전환 (Gemini Flash)
2. Description을 간결하게 작성
3. 첨부 파일 크기 줄이기

#### Claude 실행이 멈춤

**해결:**
1. "⏹ Stop" 버튼으로 중지
2. 네트워크 상태 확인
3. Claude Code CLI 재시작
4. 작업 디렉토리 권한 확인

---

## FAQ

### Q1. AgentJJ는 무료인가요?

**A:** AgentJJ 자체는 무료 오픈소스입니다. 하지만 AI 프로바이더 API는 유료입니다:
- Gemini: 무료 할당량 제공 (일 제한)
- Claude: 유료 ($5 무료 크레딧)
- OpenAI: 유료
- Ollama: 완전 무료 (로컬)

### Q2. Claude Code CLI는 꼭 필요한가요?

**A:** 예. Developer(실행자) 역할을 Claude Code CLI가 담당합니다. 설치 없이는 실행 단계를 수행할 수 없습니다.

### Q3. 여러 프로바이더를 동시에 사용할 수 있나요?

**A:** 현재는 한 번에 하나의 프로바이더만 사용 가능합니다. 하지만 작업 중간에 전환은 가능합니다.

### Q4. 생성된 플랜을 수동으로 수정할 수 있나요?

**A:** 현재 버전에서는 UI로 직접 수정 불가합니다. 향후 버전에서 추가 예정입니다.

**임시 해결책:**
1. 플랜을 복사
2. 텍스트 편집기에서 수정
3. 새로운 Goal로 입력하여 재생성 요청

### Q5. 실행 중 에러가 발생하면 어떻게 되나요?

**A:**
- 해당 Step이 FAILED 상태로 표시
- Developer 패널에 에러 메시지 출력
- 다음 Step은 계속 진행 (의존성 없는 경우)
- 전체 중단하려면 "⏹ Stop" 클릭

### Q6. 히스토리는 어디에 저장되나요?

**A:** `agentjj-flet/data/history.json` 파일에 JSON 형식으로 저장됩니다.

### Q7. 민감한 정보(API 키, 코드)는 안전한가요?

**A:**
- API 키: 환경변수로 관리, 파일에 저장 안 됨
- 코드: 로컬 디렉토리에만 저장
- 히스토리: 로컬 JSON 파일, 외부 전송 없음
- 프로바이더 API 통신: HTTPS 암호화

**주의:**
- 웹 모드를 `0.0.0.0`으로 열면 네트워크에 노출됨
- 작업 디렉토리가 공개 경로인지 확인 필요

### Q8. Standalone 모드와 웹 모드의 차이는?

**A:**

| 항목 | 웹 모드 | Standalone 모드 |
|------|---------|-----------------|
| 접근성 | 브라우저 필요 | 네이티브 앱 |
| 원격 사용 | SSH 터널 필요 | X11 포워딩 필요 |
| 성능 | 가벼움 | 무거움 (렌더링) |
| 설치 | Python만 | 추가 패키지 필요 |
| 권장 | ✓ 대부분의 경우 | 로컬 전용 |

### Q9. 실행 권한 문제 해결 방법?

**A:**
```bash
# Claude가 파일을 생성/수정하는 디렉토리 권한 확인
ls -la /path/to/working/directory

# 쓰기 권한 추가
chmod u+w /path/to/working/directory

# 또는 소유자 변경
sudo chown $USER:$USER /path/to/working/directory
```

### Q10. 다중 사용자 환경에서 사용 가능한가요?

**A:**
- 각 사용자가 별도 포트로 실행하면 가능
- 설정 파일(`data/settings.json`)은 사용자별로 독립적
- 작업 디렉토리는 사용자별로 분리 권장

```bash
# 사용자1
python main.py --mode web --port 8888

# 사용자2
python main.py --mode web --port 8889
```

---

## API 레퍼런스

### 커맨드라인 인터페이스

```bash
python main.py [OPTIONS]

Options:
  --mode {web,desktop}    Run mode (default: web)
  --port PORT             Port for web mode (default: 8888)
  --host HOST             Host for web mode (default: 127.0.0.1)
  -h, --help              Show help message
```

### 환경변수

| 변수명 | 설명 | 필수 |
|--------|------|------|
| `GOOGLE_API_KEY` | Google Gemini API 키 | Gemini 사용 시 |
| `GEMINI_API_KEY` | 대체 Gemini API 키 | Gemini 사용 시 |
| `ANTHROPIC_API_KEY` | Anthropic Claude API 키 | Claude 사용 시 |
| `OPENAI_API_KEY` | OpenAI API 키 | OpenAI 사용 시 |
| `OLLAMA_HOST` | Ollama 서버 주소 | Ollama 사용 시 |
| `LIBGL_ALWAYS_SOFTWARE` | SW 렌더링 강제 (desktop) | 선택 |
| `DISPLAY` | X11 디스플레이 (desktop) | Desktop 모드 시 |

### 설정 파일 스키마

**`agentjj-flet/data/settings.json`**
```json
{
  "theme": "dark" | "light",
  "provider": "gemini" | "anthropic" | "openai" | "ollama",
  "working_directory": "/absolute/path"
}
```

**`agentjj-flet/data/history.json`**
```json
[
  {
    "id": "uuid-string",
    "title": "Goal title",
    "description": "Goal description",
    "provider": "gemini",
    "status": "completed" | "failed" | "cancelled",
    "created_at": "2025-01-15 14:30",
    "plan_summary": "Brief plan description"
  }
]
```

### Python API (고급 사용자용)

#### PlanningService

```python
from agentjj.services.planning_service import PlanningService
from agentjj.services.providers import ProviderType
from agentjj.models.goal import ProjectGoal

# 서비스 초기화
service = PlanningService(provider_type=ProviderType.GEMINI)

# 플랜 생성 (동기)
goal = ProjectGoal(title="My Task", description="Task details")
plan = await service.create_plan(goal)

# 스트리밍 방식
async for chunk in service.create_plan_stream(goal, context=""):
    print(chunk, end="")
```

#### ClaudeService

```python
from agentjj.services.claude_service import ClaudeService

# 서비스 초기화
claude = ClaudeService(
    working_directory="/tmp",
    skip_permissions=True  # --dangerously-skip-permissions
)

# 명령 실행 (스트리밍)
async for chunk in claude.execute_stream("Create hello.py"):
    print(chunk, end="")

# 실행 취소
await claude.cancel()
```

---

## 부록

### A. 프로바이더별 모델 목록

#### Gemini
- `gemini-2.0-flash` (기본)
- `gemini-2.0-flash-lite`
- `gemini-2.5-flash`
- `gemini-2.5-pro`

#### Anthropic Claude
- `claude-sonnet-4-5-20250929` (기본)
- `claude-haiku-4-5-20251001`
- `claude-opus-4-5-20251101`

#### OpenAI
- `gpt-4o`
- `gpt-4o-mini` (기본)
- `gpt-4-turbo`
- `gpt-3.5-turbo`

#### Ollama
- `llama3.2` (기본)
- `llama3.1`
- `mistral`
- `codellama`
- `deepseek-coder`
- `qwen2.5-coder`

### B. 단축키 (향후 구현)

| 단축키 | 기능 |
|--------|------|
| `Ctrl+Enter` | Create Plan |
| `Ctrl+E` | Execute |
| `Ctrl+S` | Stop |
| `Ctrl+R` | Resume |
| `Ctrl+H` | History |
| `Ctrl+T` | Theme Toggle |

### C. 로그 파일 위치

```
/tmp/flet-output.log      # 웹 모드 출력
/tmp/flet-desktop.log     # 데스크톱 모드 출력
/tmp/agentjj.log          # nohup 실행 시
```

### D. 지원 파일 형식 (첨부)

**코드:**
- `.py`, `.js`, `.ts`, `.tsx`, `.jsx`
- `.java`, `.c`, `.cpp`, `.h`, `.hpp`
- `.go`, `.rs`, `.rb`, `.php`

**데이터:**
- `.json`, `.yaml`, `.yml`, `.xml`, `.csv`, `.toml`

**문서:**
- `.md`, `.txt`, `.rst`

**이미지:**
- `.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`

**기타:**
- `.pdf`, `.log`, `.env`

### E. 기여 및 버그 리포트

- GitHub Issues: (저장소 URL)
- Email: support@agentjj.dev
- 문서 개선 제안 환영

---

## 업데이트 이력

### v1.0.0 (2025-02-05)
- 초기 릴리스
- Gemini, Claude, OpenAI, Ollama 프로바이더 지원
- 웹/데스크톱 모드
- 히스토리 관리
- Stop/Resume 기능
- 파일 첨부
- Gemini Code Execution/Google Search

---

## 라이선스

MIT License

---

**AgentJJ** - AI-Powered Development Orchestrator
Made with ❤️ by the AgentJJ Team
