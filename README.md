# 회로도와 PCB의 넷리스트 비교

[`compare_netlists.py`](./compare_netlists.py)는 OrCAD Capture 회로도와 Allegro PCB에서 내보낸 넷리스트를 비교하는 Python 3 스크립트입니다. 각 핀을 `부품 참조명.핀 번호`(예: `J4.1`)로 식별하고, 같은 네트에 속한 핀들의 집합이 양쪽에서 일치하는지 검사합니다. Python 표준 라이브러리만 사용합니다.

## 실행 방법

같은 설계 버전에서 아래 두 파일을 내보냅니다.

| 인자 순서 | 입력 파일 | 지원 형식 |
| --- | --- | --- |
| 1 | 회로도 넷리스트 | Capture의 `pstxnet.dat`(PSTXNET) 또는 Telesis `.net` |
| 2 | PCB 넷리스트 | Allegro의 **Netlist w/Properties** 텍스트 출력. 파일에 `$NETS`와 `$END`가 있어야 합니다. |

스크립트와 입력 파일 두 개를 같은 폴더에 둔 뒤, 그 폴더에서 터미널을 열고 실행합니다. PCB 출력 파일 이름이 다르면 마지막 인자를 바꿉니다.

```shell
python compare_netlists.py pstxnet.dat netlist.txt
```

파일이 서로 다른 폴더에 있으면 각 파일의 경로를 지정합니다. 예를 들어 Windows에서는 다음과 같이 실행하고 결과를 저장할 수 있습니다.

```cmd
python "D:\PCB Tools\compare_netlists.py" "D:\Board Rev A\pstxnet.dat" "D:\Board Rev A\netlist.txt" > comparison.txt
```

## 결과 읽기

첫 두 줄은 입력별 네트 수와 핀 수를 보여줍니다. 마지막 줄의 `CONNECTIVITY: MATCH`는 모든 핀 식별자와 네트별 핀 구성이 일치한다는 뜻입니다. 차이가 하나라도 있으면 `CONNECTIVITY: DIFFERENT`가 출력됩니다.

| 출력 | 의미 |
| --- | --- |
| `SCHEMATIC_ONLY` | 해당 핀 식별자가 회로도에만 있습니다. |
| `PCB_ONLY` | 해당 핀 식별자가 PCB에만 있습니다. |
| `CONNECTION_DIFF` | 양쪽에 공통 핀이 있지만 그 핀과 같은 네트에 속한 핀 목록이 다릅니다. `common`은 양쪽에 공통인 핀, `only_on_sch_net`과 `only_on_pcb_net`은 각각 해당 쪽 네트에만 속한 핀입니다. |
| `NAME_ONLY` | 핀 구성은 같고 네트 이름만 다릅니다. 이 차이만 있으면 최종 결과는 `MATCH`입니다. |

예를 들어 `CONNECTION_DIFF` 행에 `SCH=GND`, `PCB=CLK`, `common=J4.1`이 나오면, 회로도는 J4의 1번 핀을 GND에, PCB는 같은 번호의 핀을 CLK에 할당한 것입니다. 커넥터 데이터시트와 대조해 회로도 심볼의 핀 번호와 풋프린트의 패드 번호가 같은 물리적 접점을 가리키는지 확인하세요.

## 비교 범위와 종료 코드

- 핀 식별자는 문자열 그대로 비교합니다. 예를 들어 `J2.01`과 `J2.1`은 서로 다른 핀으로 처리됩니다. 부품 참조명이 바뀌었거나 심볼과 풋프린트의 핀 번호 체계가 다르면 대응표를 별도로 확인해야 합니다.
- 내보낸 파일에 포함된 `NC` 핀도 비교합니다. 양쪽 출력에 모두 빠진 핀은 검사할 수 없습니다.
- 검사 범위는 두 파일에 기록된 논리적 연결입니다. 실제 동박의 배선 완료 여부, 단락 및 설계 규칙은 PCB 편집기에서 별도로 확인하세요.
- 종료 코드 **0**은 연결 일치, **1**은 연결 차이, **2**는 실행 인자·파일 경로·입력 형식 등의 오류입니다. `No such file or directory`가 나오면 터미널의 현재 폴더와 명령에 넣은 파일 경로를 확인하세요.
