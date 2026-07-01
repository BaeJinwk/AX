"""
data/ 폴더 실시간 감시 → 새 CSV 추가/수정 감지 시 generate_report.py 자동 실행
사용법: py -X utf8 watch_pipeline.py  (Ctrl+C로 종료)

계산(합계·ROI·변화율·이슈 후보)만 자동 생성한다.
해석·이슈 선정·기획안 작성은 이 결과를 보고 Claude Code 대화에서 별도로 진행한다.
"""
import io
import time
import contextlib
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

import generate_report as gr

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'output'
DEBOUNCE_SECONDS = 3  # 같은 파일에 대한 중복 이벤트(저장 중 여러 번 발생) 무시 간격


def process_csv(path: Path):
    out_path = OUTPUT_DIR / f"calc_{path.stem}.md"
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            gr.run(str(path))
    except Exception as e:
        print(f"[오류] {path.name} 처리 실패: {e}")
        return
    out_path.write_text(
        f"# 계산 결과 (자동 생성, 해석 없음) — {path.name}\n\n"
        f"> generate_report.py 자동 실행 결과. 이슈 해석·권장 조치·기획안은 이 수치를 보고 별도로 작성.\n\n"
        f"```\n{buf.getvalue()}```\n",
        encoding='utf-8',
    )
    print(f"[완료] {path.name} -> output/{out_path.name}")


class CsvHandler(FileSystemEventHandler):
    def __init__(self):
        self._last_processed = {}

    def _maybe_process(self, path_str):
        path = Path(path_str)
        if path.suffix.lower() != '.csv' or not path.exists():
            return
        now = time.monotonic()
        last = self._last_processed.get(path)
        if last is not None and now - last < DEBOUNCE_SECONDS:
            return
        self._last_processed[path] = now
        time.sleep(0.5)  # 파일 쓰기가 끝날 시간을 잠깐 준다
        print(f"[감지] {path.name}")
        process_csv(path)

    def on_created(self, event):
        if not event.is_directory:
            self._maybe_process(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._maybe_process(event.src_path)


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    handler = CsvHandler()
    observer = Observer()
    observer.schedule(handler, str(DATA_DIR), recursive=False)
    observer.start()
    print(f"[워처 시작] {DATA_DIR} 감시 중... CSV를 넣으면 자동 계산됩니다. (Ctrl+C 종료)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
    print("[워처 종료]")


if __name__ == '__main__':
    main()
