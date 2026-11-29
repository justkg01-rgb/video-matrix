# VIDEO MATRIX

하나의 영상을 수백 대의 브라운관 모니터 벽으로 다시 짜는 웹 도구.
각 모니터 자리에 원본의 그 부분과 색·밝기가 가장 가까운 푸티지를 골라 틀고,
푸티지의 질감은 살린 채 평균 색만 원본 쪽으로 옮긴다. 멀리서는 원본, 가까이서는 푸티지들로 보인다.

- **메인 영상**: 사용자가 페이지에서 직접 넣음 (파일 열기, 끌어다 놓기, 카메라). 서버로 업로드되지 않음.
- **푸티지**: 관리자가 지정한 폴더의 영상으로 만든 아틀라스(`atlas/`)를 사용.

## 구성

| 경로 | 내용 |
|---|---|
| `index.html` | 페이지 전체 (WebGL 합성, UI, 녹화) |
| `tools/make_atlas.py` | 푸티지 폴더 → `atlas/atlas.mp4` + `atlas/atlas.json` |
| `atlas/` | 생성된 아틀라스 (커밋 대상) |

원본 푸티지 폴더는 저장소에 올리지 않는다 (`.gitignore`).

## 현재 아틀라스의 푸티지 출처

`atlas/`는 아래 17개 영상에서 각 3구간(8초)씩, 총 51타일로 만들었다. 각 영상의 권리는 원저작자에게 있으며,
비상업 개인 작업용으로만 사용한다.

| 영상 | 출처 |
|---|---|
| COVID-19: View of Empty Streets Worldwide | https://youtu.be/C_TpK-d0cUc |
| Astronaut's Amazing View of Earth From Inside the ISS | https://youtu.be/usZ9os-5b-M |
| The Ramp \| Roadster | https://youtu.be/7p5LxFdc-Qg |
| 오징어 게임 \| 공식 예고편 \| 넷플릭스 | https://youtube.com/watch?v=b96oSVw75lA |
| Before and after videos show much of Gaza reduced to ruins | https://youtu.be/Iv5l0DFrSNc |
| KPop Demon Hunters \| Official Trailer \| Sony Animation | https://youtube.com/watch?v=3JTVQTk36R8 |
| Pick, Carry, Place, Repeat \| Inside the Lab with Atlas | https://youtu.be/v8UaiRgqvlc |
| Bong Joon Ho wins Best Director \| 92nd Oscars (2020) | https://youtu.be/ekMl5VHBH4I |
| 지금까지 보지 못했던 롯데월드타워의 모습! | https://youtube.com/watch?v=T9xmIQFvrCk |
| FULL BROADCAST Starship Flight 15 (23시간 중 20초 × 5구간) | https://youtube.com/watch?v=b9rQXkmgkdA |
| Pexels 12734537 | https://www.pexels.com/ko-kr/video/12734537/ |
| President Trump Gaggles with Press Upon Arrival at the White House, Oct. 6, 2026 (Wikimedia Commons, 480p) | https://commons.wikimedia.org/wiki/File:President_Trump_Gaggles_with_Press_Upon_Arrival_at_the_White_House,_Oct._6,_2026.webm |
| 서울의 대표 쇼핑몰 / 롯데 월드몰 구석구석 보기 / 석촌 호수 공원 | https://www.youtube.com/watch?v=B8BPxQmhi40 |
| 9/11 Video | https://www.youtube.com/watch?v=fCSm-tGb6Ok |
| BTS (방탄소년단) 'Dynamite' Official MV | https://www.youtube.com/watch?v=gdZLi9oWNZg |
| Transformers \| Official Trailer \| Paramount Movies | https://www.youtube.com/watch?v=CbX_SIz_9fk |
| 'We swam to Hong Kong for freedom half a century ago. What now?' | https://www.youtube.com/watch?v=h1SBU4jd9h4 |

## 1. 푸티지로 아틀라스 만들기

필요: Python 3.9+, FFmpeg (`ffmpeg`, `ffprobe`가 PATH에 있어야 함)

```
python tools/make_atlas.py "D:\푸티지 폴더"
```

- 폴더 안의 영상(mp4, mov, m4v, webm, mkv, avi, mts, mxf)을 이름순으로 사용
- 영상 하나에서 여러 구간을 고르게 뽑아 타일을 최대 64개까지 채움 (영상 12개면 각 5구간 = 60타일)
- 각 구간을 160×120(4:3) 타일로 잘라 8칸 격자 영상 하나로 합침
- 짧은 영상은 한 구간만 쓰고 반복해서 루프 길이를 채움
- 루프 끝을 크로스페이드해 이음새가 튀지 않음

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `-o` | `atlas` | 출력 폴더 |
| `-d` | `8` | 루프 길이(초) |
| `--fade` | `0.5` | 루프 이음새 크로스페이드(초), `0`이면 끔 |
| `--crf` | `18` | 화질 (높일수록 용량 작아짐) |
| `--max` | `64` | 최대 타일 수 |
| `-n` | `auto` | 영상 하나에서 뽑을 구간 수 (`auto` = 최대 타일 수 ÷ 영상 수) |

## 2. 실행

푸티지 영상은 보안 정책상 `file://`로는 읽히지 않으므로 로컬 서버로 연다.

```
python -m http.server 8765
```

브라우저에서 `http://localhost:8765` 접속.
`http://localhost:8765/#admin` 으로 열면 관리자 패널(푸티지 목록, 개별 파일·링크 추가, 아틀라스 보기)이 보인다.

## 조작

- **모자이크**: 가로 모니터 수, 색 맞춤 강도, 원본 섞기, 원본 전체가 뜨는 모니터 비율
- **리듬**: 자연(모니터마다 제각각) / 파도(박자마다 대각선) / 일제(박자마다 한꺼번에)
- **전환 효과**: 랜덤 섞기 / 노이즈 / 롤 / 와이프 / 브라운관(꺼졌다 켜짐) / 디졸브 / 글리치 / 픽셀 / 줌, 전환 길이 조절.
  파도·일제 리듬에서는 한 박자 안의 모든 모니터가 같은 전환을 쓴다.
- **모니터**: 베젤, 브라운관 곡률, 주사선·노이즈
- **출력**: 녹화(mp4 지원 브라우저는 mp4, 아니면 webm), 전체화면(`F`), 재생/정지(`Space`)

## 설정 (`index.html` 상단)

```js
const ATLAS = 'atlas/atlas.json';   // 아틀라스 경로, 쓰지 않으면 ''
const FOOTAGE = [ /* 개별 영상 경로·링크 (선택) */ ];
```

- 아틀라스가 없으면 내장 샘플 푸티지(절차 생성)로 동작한다.
- 외부 링크는 CORS가 허용된 직접 영상 주소만 가능 (유튜브·인스타 링크 불가).
- 개별 영상은 20~30개를 넘기면 무거워지므로 아틀라스 사용을 권장.
