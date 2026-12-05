# MySudoku 빠른 시작

압축을 풀고 터미널에서 `MySudoku` 폴더로 이동하세요. Python 3.10 이상, Tkinter, 그래픽 데스크톱 환경이 필요합니다.

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Windows 설치 명령은 [README](README.md#install-and-play)에 있습니다.

## 4×4로 시연하기

1. **Board**에서 **4**를 선택하고 Easy, Medium, Hard 중 하나를 고른 뒤 **New game**을 누릅니다. 각 행·열·2×2 박스에 네 기호를 한 번씩 넣습니다.
2. 빈 칸을 선택하고 캐릭터를 입력합니다. **Numbers** 또는 **Characters**를 눌러 숫자와 캐릭터 화면을 전환합니다.
3. **Notes**로 후보를 적고 **Undo**로 직전 변경을 되돌립니다. 정답이 아닌 숫자나 캐릭터를 넣으면 칸이 빨갛게 표시되고 기회 1회가 줄어듭니다. 세 번째 실수 후에는 **New game**으로 새 퍼즐을 시작할 수 있습니다. **Hint**는 다음에 채울 수 있는 칸 하나를 알려 줍니다.
4. **My characters**에서 PNG 또는 JPG를 등록하면 보드에 맞는 정사각형 스티커로 저장됩니다. 인물 배경 제거를 사용하려면 `python -m pip install -r requirements-stickers.txt`를 실행한 뒤 **Remove background from person photos**를 켜세요. 게임을 닫았다가 다시 열면 진행 상태와 이미지 설정을 불러옵니다.

## 9×9 난이도 선택하기

**Board**에서 **9**를 선택한 뒤 **Beginner, Easy, Medium, Hard, Expert, Extreme** 중 하나를 고르고 **New game**을 누릅니다. 선택한 난이도는 새 퍼즐부터 적용됩니다.

난이도가 높을수록 처음부터 채워진 칸이 줄어듭니다. **Expert**와 **Extreme**에서는 후보가 하나뿐인 칸이나 숫자가 들어갈 자리가 한 곳뿐인 경우만 찾아서는 끝까지 풀 수 없어 추가 추론이 필요합니다.

## 핵심 알고리즘

보드에는 캐릭터 이미지 대신 1부터 보드 크기까지의 숫자를 저장합니다. 빈 칸은 0입니다. 풀이기는 행·열·박스에서 이미 사용된 숫자를 제외해 후보를 구합니다. 후보가 가장 적은 칸을 먼저 시도하고, 막히면 이전 칸으로 돌아갑니다. 생성기는 완성 보드에서 단서를 하나씩 지울 때마다 풀이기를 실행하고, 해가 정확히 하나일 때만 삭제를 확정합니다.

자동 테스트는 `python -m unittest -v`로 실행합니다. 현재 지원 보드는 4×4와 9×9이며, 16×16과 32×32는 추후 확장 예정입니다.
