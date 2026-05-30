# Multi-Agent Email Classification Pipeline

더미 메일 데이터를 JSON으로 정규화한 뒤, 여러 에이전트가 병렬로 이메일을 분류하고 후속 조치를 생성하는 백엔드 과제 구현입니다.

## 1. 프로젝트 개요

이 프로젝트는 Gmail OAuth 또는 더미 메일 데이터를 입력으로 받아 다음 5개 카테고리로 분류합니다.

- `SPAM`
- `NO_RESPONSE_NEEDED`
- `NEEDS_HUMAN_DECISION`
- `NO_DECISION_NEEDED`
- `AUTO_REPLY`

현재 구현은 과제 제출과 시연이 쉬운 더미 메일 기반이며, Gmail OAuth는 `tools/gmail_tool.py`에 확장 지점을 남겨두었습니다.

## 2. 시스템 아키텍처

```text
data/dummy_mails.json
  -> DummyMailTool
  -> JsonConverter
  -> ThreadPoolExecutor
  -> ClassifierAgent
  -> SpamAgent / ReplyAgent / ScheduleAgent
  -> data/*.json, outputs/*.json
```

병렬 처리는 `main.py`의 `ThreadPoolExecutor`로 수행합니다. 각 이메일은 독립 작업으로 처리되고, 결과는 마지막에 모아서 JSON 파일로 저장합니다.

## 3. 에이전트 역할

- `ClassifierAgent`: 키워드와 첨부파일 여부를 기준으로 이메일을 5개 카테고리 중 하나로 분류합니다.
- `SpamAgent`: 스팸 메일을 스팸 DB 레코드로 변환합니다.
- `ReplyAgent`: 자동 답장 가능한 메일의 발신 초안을 생성합니다.
- `ScheduleAgent`: 회의/일정 메일에서 간단한 일정 데이터를 추출합니다.

## 4. 메일 분류 기준

- 스팸: 광고, 무료, 당첨, 카지노, 대출 등
- 응답 불필요: 공지, 뉴스레터, 확인 바랍니다, 업데이트 안내 등
- 사람 판단 필요: 승인, 계약, 결제, 채용, 견적, 첨부파일 등
- 자동 답장 가능: 회의, 일정, 가능하신가요, 문의, 질문 등
- 의사 결정 불필요: 시스템 알림, 완료 보고, 처리 완료 등

첨부파일이 있는 메일은 기본적으로 사람 검토 큐에 넣습니다.

## 5. 실행 방법

별도 외부 패키지는 필요하지 않습니다.

```powershell
cd D:\Python\Epitech_Project
.\venv\Scripts\python.exe main.py --source dummy --workers 5
```

일반 Python도 사용할 수 있습니다.

```powershell
python main.py --source dummy --workers 5
```

## 6. 입력/출력 JSON 예시

입력 더미 메일:

```json
{
  "id": "mail_001",
  "from": "planner@example.com",
  "to": "me@example.com",
  "subject": "회의 일정 확인 요청",
  "body": "다음 주 월요일 오후 2시에 프로젝트 회의 가능하신가요?",
  "date": "2026-05-30T10:00:00",
  "attachments": []
}
```

분류 결과:

```json
{
  "mail_id": "mail_001",
  "category": "AUTO_REPLY",
  "reason": "일정 확인 또는 간단한 문의로 자동 답장 생성이 가능합니다.",
  "confidence": 0.84,
  "required_actions": ["generate_reply", "update_schedule"],
  "priority": "medium"
}
```

생성 파일:

- `outputs/classified_results.json`
- `outputs/summary.json`
- `outputs/processing_logs.json`
- `outputs/failed_mails.json`
- `data/spam_list.json`
- `data/sent_mails.json`
- `data/schedules.json`
- `data/human_review_queue.json`

## 7. 테스트 결과

테스트는 표준 라이브러리 `unittest`로 실행합니다.

```powershell
python -m unittest discover -s tests
```

확인 항목:

- 더미 메일 10개 이상 존재
- 원시 메일의 내부 JSON 스키마 변환
- 분류 결과가 5개 카테고리 중 하나인지 확인
- 병렬 파이프라인 결과 누락 여부 확인
- 스팸, 자동 답장, 일정, 사람 검토 큐 산출물 생성 확인

## 8. 한계점 및 개선 방향

- 현재 분류는 키워드 기반이라 문맥 이해가 제한적입니다.
- Gmail OAuth는 확장 지점만 제공하며 실제 토큰 플로우는 구현하지 않았습니다.
- 실제 메일 발송과 캘린더 API 업데이트 대신 JSON 파일 저장으로 시뮬레이션합니다.
- 개선 시 LLM 기반 분류, SQLite 저장소, 실제 Gmail/Google Calendar 연동, 재시도 큐를 추가할 수 있습니다.

