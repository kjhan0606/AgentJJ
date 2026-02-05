# AgentJJ - AI Development Orchestrator

**AgentJJ**는 Auditor(감독자)와 Developer(개발자) 두 AI 에이전트가 협업하여 복잡한 소프트웨어 개발 작업을 자동으로 수행하는 AI 기반 오케스트레이터입니다.

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-brightgreen.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## ✨ 주요 특징

- 🎯 **자연어 기반 작업 지시**: 복잡한 개발 작업을 자연어로 요청
- 🔍 **AI 감독자 (Auditor)**: 작업을 분석하고 단계별 실행 계획 자동 생성
- 🛠 **AI 개발자 (Developer)**: Claude Code CLI로 계획을 실제 코드로 실행
- 📊 **실시간 모니터링**: 각 단계의 진행 상황을 실시간으로 확인
- 💾 **히스토리 관리**: 모든 작업 이력 자동 저장
- 🔄 **다중 프로바이더**: Gemini, Claude, OpenAI, Ollama 지원
- ⏸ **중단/재개**: 작업 중단 후 원하는 시점부터 재개 가능
- 🌐 **웹/데스크톱 모드**: 브라우저 또는 네이티브 앱으로 실행

## 🏗 아키텍처

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  Commander  │ ───> │   Auditor    │ ───> │  Developer  │
│  (사용자)   │      │ (플래너 AI)  │      │ (실행 AI)   │
└─────────────┘      └──────────────┘      └─────────────┘
                           │                      │
                        Planning              Execution
                     (Gemini/Claude)      (Claude Code CLI)
```

## 🚀 빠른 시작

### 1. 설치

```bash
# 저장소 클론
git clone git@github.com:kjhan0606/AgentJJ.git
cd AgentJJ

# 의존성 설치
pip install -r requirements.txt
```

### 2. API 키 설정

```bash
# Gemini 사용 시
export GOOGLE_API_KEY="your-google-api-key"

# Claude 사용 시
export ANTHROPIC_API_KEY="sk-ant-..."

# OpenAI 사용 시
export OPENAI_API_KEY="sk-..."
```

### 3. 실행

```bash
cd agentjj-flet
python main.py --mode web
```

브라우저에서 http://127.0.0.1:8888/ 접속

## 📖 문서

- **[완벽한 매뉴얼](MANUAL.md)** - 상세한 사용 가이드
- **[API 키 발급 가이드](MANUAL.md#api-키-설정)**
- **[문제 해결](MANUAL.md#문제-해결)**
- **[FAQ](MANUAL.md#faq)**

## 💡 사용 예시

### 예시 1: 웹 크롤러 개발

**Goal:**
```
Python으로 뉴스 사이트를 크롤링하는 스크립트 만들기
- BeautifulSoup 사용
- 최신 기사 10개 제목과 링크 추출
- CSV 파일로 저장
```

**결과:**
- Auditor가 3개 Phase 계획 생성
- Developer가 순차적으로 구현
- 완성된 스크립트 생성 및 테스트 완료

### 예시 2: REST API 구현

**Goal:**
```
FastAPI로 사용자 CRUD REST API 구현
- SQLite 데이터베이스
- Pydantic 스키마
- 4개 엔드포인트 (GET, POST, PUT, DELETE)
```

**결과:**
- 완전한 API 서버 코드 생성
- 데이터베이스 모델 정의
- 엔드포인트 테스트 완료

## 🖥 스크린샷

```
┌─────────────────────────────────────────────────────────────┐
│  AgentJJ  |  Provider: 🔷 Gemini  |  Theme: 🌙            │
├──────┬──────────────┬──────────────────┬────────────────────┤
│ Side │  📋 Commander │  🔍 Auditor     │  🛠 Developer      │
│ bar  │              │                  │                    │
│      │  [Goal Input]│  [Plan Output]   │  [Claude Output]   │
│ 🎯   │              │                  │                    │
│ 📜   │  [Plan View] │  [Phase/Steps]   │  [Execution Log]   │
│ 📊   │              │                  │                    │
├──────┴──────────────┴──────────────────┴────────────────────┤
│  ● Gemini Connected  ● Claude Ready  📂 /home/user/...     │
└─────────────────────────────────────────────────────────────┘
```

## 🛠 기술 스택

- **Frontend**: Flet 0.80.5 (Flutter 기반)
- **Backend**: Python 3.10+
- **AI Providers**:
  - Google Gemini (Planning)
  - Anthropic Claude (Planning/Execution)
  - OpenAI GPT-4 (Planning)
  - Ollama (Local Planning)
- **Execution Engine**: Claude Code CLI

## 📋 시스템 요구사항

### 필수
- Python 3.10 이상
- 2GB RAM 이상 (권장 4GB)
- Linux (Rocky Linux 9.6+, Ubuntu 20.04+)
- 인터넷 연결 (API 호출용)

### 웹 모드 (권장)
- 모던 브라우저 (Chrome, Firefox, Safari, Edge)
- SSH 포트 포워딩 지원

### Standalone 모드
```bash
# Rocky Linux 9
sudo dnf install -y libglvnd-gles libglvnd-opengl vulkan-loader mesa-vulkan-drivers zenity
```

## 🔧 설정

### 프로바이더 선택

| 프로바이더 | 장점 | 추천 용도 |
|-----------|------|----------|
| 🔷 **Gemini** | 무료 할당량, 빠른 응답 | 일반 개발 |
| 🟠 **Claude** | 긴 컨텍스트, 정확한 코드 | 복잡한 작업 |
| 🟢 **OpenAI** | 안정적, 풍부한 생태계 | 일반 용도 |
| 🏠 **Ollama** | 완전 무료, 오프라인 | 민감한 작업 |

### 작업 디렉토리 설정

```bash
# 웹 UI에서 또는 설정 파일 수정
agentjj-flet/data/settings.json
{
  "working_directory": "/path/to/your/project"
}
```

## 🤝 기여

기여를 환영합니다!

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 로드맵

- [ ] 플랜 수동 편집 UI
- [ ] 다중 프로바이더 동시 비교
- [ ] 플러그인 시스템
- [ ] 음성 입력/출력
- [ ] Docker 컨테이너 지원
- [ ] 통계 대시보드
- [ ] 단축키 커스터마이징

## 🐛 버그 리포트

버그를 발견하셨나요? [이슈를 생성](https://github.com/kjhan0606/AgentJJ/issues)해 주세요.

## 📄 라이선스

MIT License - 자세한 내용은 [LICENSE](LICENSE) 참조

## 👥 제작자

- **kjhan0606** - [GitHub](https://github.com/kjhan0606)
- **Claude Sonnet 4.5** - AI 개발 협력

## 🙏 감사의 말

- [Flet](https://flet.dev) - 아름다운 UI 프레임워크
- [Anthropic](https://anthropic.com) - Claude API 및 Claude Code CLI
- [Google](https://ai.google.dev) - Gemini API
- 모든 기여자분들께 감사드립니다

---

**AgentJJ** - AI-Powered Development Orchestrator
Made with ❤️ by kjhan0606
