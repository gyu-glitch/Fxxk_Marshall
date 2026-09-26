# Marshall Stanmore II — Interaction Sounds / BT 연결음 APK 분석

분석 대상: 사용자가 기기에서 추출한 `Marshall Bluetooth.apk` (77,214,535 bytes, classes.dex ~ classes6.dex).
도구: jadx 1.5.1. 아래 클래스명은 난독화된 jadx 출력 기준이다.

## 결론 요약

1. **Stanmore II는 `UISoundsDataProcessor`/`Connection` 비트 경로를 쓰지 않는다.**
   그 경로는 신형 Zound GATT 기기(`BLE_DEVICE`)용이다. Stanmore II의 모든 변형(Joplin-M, Lite, V2, V3)은
   `TYMPHANY_DEVICE`라서, 완전히 다른 Tymphany `TAProtocol` 스택을 쓴다.
2. Stanmore II의 "INTERACTION SOUNDS" 화면에는 스위치가 두 개 정의되어 있다: `Power`, `Media Control`.
   Stanmore II 계열에서는 `Media Control`이 숨겨져 있어 **`Power` 하나만 보이고, 그것만 전송된다.**
3. BLE로는 AudioControl characteristic에 **1바이트 명령**을 쓴다.
   - Power sound OFF/ON = `0x10` / `0x11`
   - Media Control sound OFF/ON = `0x12` / `0x13` (프로토콜에는 있지만 Stanmore II UI에서는 숨김)
   - `0x14`/`0x15` (ANC sound), `0x16`/`0x17` (config button sound)는 헤드폰용이고 Stanmore II에는 보내지 않는다.
4. Tymphany 스택 전체에 **"Connection" / "BT 연결음" 전용 명령·비트·필드는 없다.**
   앱이 보낼 수 있는 사운드 관련 값은 위의 4쌍뿐이다.

## 근거 (코드 위치)

### 1) Stanmore II = TYMPHANY_DEVICE
`com/zoundindustries/marshallbt/model/device/DeviceSubType.java`

| enum | getDeviceType() | getProductName() |
|---|---|---|
| JOPLIN_M | TYMPHANY_DEVICE | STANMORE II |
| JOPLIN_M_LITE | TYMPHANY_DEVICE | STANMORE II LITE |
| JOPLIN_M_V2 | TYMPHANY_DEVICE | STANMORE II V2 |
| JOPLIN_M_V3 | TYMPHANY_DEVICE | STANMORE II V3 |

`S3/g.java` `U(byte[])`: 광고 데이터 `bytes[1]` 값으로 모델을 판별한다. 1=JOPLIN_M, 4=M_LITE, 6=M_V2, 9=M_V3.
기기 객체: `L4/e.java`(JOPLIN_M), `L4/d.java`, `L4/f.java`, `L4/g.java` → `K4.a` → 상태 컨트롤러 `model/device/state/P1.java`.

### 2) 이전 보고의 `UISoundsDataProcessor`는 다른 기기군용
`com/zoundindustries/bleprotocol/connectionservice/api/gatt/wrappers/zound/UISoundsDataProcessor.java`
- `UISoundItem`: UI_SOUNDS(0), **CONNECTION(1)**, AUDIO_PLAYBACK(2), VOLUME(3), CALL_HANDLING(4), CHARGING(5),
  ACTION_BUTTON(6), VOICE_PROMPTS(7), ANC(8), BATTERY_LEVEL(9), TOUCH_CONTROL(10), WEAR_DETECT(11)
- 2바이트 little-endian 비트마스크이고, 모두 켜짐은 `0x0FFF`다.
- 이 값은 `BLECharacteristic.UI_SOUNDS`에 쓰인다. UUID는 `0000000b-1337-1dea-feed-c0ffee70c0de`(ZOUND),
  레거시는 `0000aa12-0000-1000-8000-00805f9b34fb`다. 서비스는 `0000fccd-…`(ZOUND) 또는 `0000aa00-…`(LEGACY_ZOUND).
- 사용처는 `BLEDeviceStateController`(= `BLE_DEVICE`)와 `Feature.SOUNDS_AND_PROMPTS_SETTINGS`뿐이다.
  Tymphany 기능 목록(`M4/b.java`)에는 이 Feature가 없다.

즉 "Connection 비트"는 실재하지만, Stanmore II와는 대화하지 않는 코드 경로에 있다.

### 3) Stanmore II 기능 목록
`M4/b.java` (Tymphany feature provider). JOPLIN_M은 set `f13142l`:
`CONNECTION_STATE, PLAY_CONTROL, SONG_INFO, VOLUME, SPEAKER_INFO, RENAME, SOUNDS_SETTINGS, AUDIO_SOURCE,
COUPLING_CONNECTION, COUPLING_CHANNEL, EQ_CUSTOM_SETTING, LIGHT, AUX_SOURCE_CONFIGURABLE, OTA_UPDATE,
TYMPHANY_OTA_UPDATE, FORCED_OTA_UPDATE, BLUETOOTH_SOURCE, RCA_SOURCE, AUX_SOURCE`
- `SOUNDS_SETTINGS_MEDIA_CONTROL`은 **어떤 Joplin 변형의 set에도 없다.**

### 4) UI → 명령
- 레이아웃 `res/layout/fragment_sounds.xml`: `sounds_switch_power`("Power"), `sounds_switch_media`("Media Control").
  제목은 `sounds_and_prompts_title_uc` = "INTERACTION SOUNDS".
- `ui/fragment/device/settings/sounds/g.java`: media 스위치는 `E2(SOUNDS_SETTINGS_MEDIA_CONTROL)`일 때만 표시한다.
  변경하면 `w1(new k(power, media))`를 호출한다.
- `P1.w1(k)`:
  ```java
  this.f71301o.K0(taSystem, soundNotification.b());          // power
  if (E2(Feature.SOUNDS_SETTINGS_MEDIA_CONTROL))
      this.f71301o.g(taSystem, soundNotification.a());       // media (Stanmore II: 실행 안 됨)
  ```
- `com/tym/.../TAService/TAPlayControlService/a.java`:
  - `K0(h, z)` → `A(h, AudioControlStatus, z ? 17 : 16)` → **0x11 / 0x10**
  - `g(h, z)`  → `A(h, AudioControlStatus, z ? 19 : 18)` → **0x13 / 0x12**
  - `T(h, z)`  → 21 / 20 (ANC sound), `a0(h, z)` → 23 / 22 (config button sound). 앱 안에 Stanmore II 쪽 호출부는 없다.
  - 나머지 AudioControlStatus 쓰기: 0/1/2/3(재생 제어), 12~15(소스 선택: BT=12, AUX=13, RCA=14, USB=15).
    **연결음 관련 값은 없다.**

### 5) BLE 계층
- `assets/QCC3008.json`: `"Services":["0000fe8F-…"], "USE_TYPE":"Marshall", "KEY_MODE":0` → Standard 모드.
- `TABluetoothLowEnergy/Proxy/d.java` `A()`: Standard 모드에서 Integer 값을 `new byte[]{(byte) value}` **1바이트** 그대로 쓴다
  (헤더나 체크섬 없음).
- `TABluetoothLowEnergyDefaults`:
  - `AudioControlStatus` / `AudioPowerSound` / `AudioMediaSound` / … → `CharacteristicType.AudioControl`
  - AudioControl UUID = `4446CF5F-12F2-4C1E-AFE1-B15797535BA8`
  - 서비스: `USE_TYPE == "Marshall"`이면 `0000fe8f-0000-1000-8000-00805f9b34fb`
- 읽기와 notify 응답은 `TAPlayControlService.Z()`가 파싱한다:
  `[0]=source, [1]=playback, [2]=volume, [3]=power sound(1=ON), [4]=media sound, ([5]=ANC sound, [6]=button sound)`.

## 최종 값

```
Service UUID        : 0000fe8f-0000-1000-8000-00805f9b34fb
Characteristic UUID : 4446cf5f-12f2-4c1e-afe1-b15797535ba8   (AudioControl, read/write/notify)
현재 상태 읽기       : read → 예) 01 01 xx 00 01   (AUX, Pause, vol, power=OFF, media=ON)
Interaction Sounds  : write 0x10 (OFF) / 0x11 (ON)            ← 앱 UI "Power"
숨겨진 항목          : write 0x12 (OFF) / 0x13 (ON)            ← "Media Control", Stanmore II UI에서 숨김
Connection 전용 bit  : 존재하지 않음 (Tymphany 프로토콜에 해당 명령/필드 없음)
```
(예시 바이트는 필드 배치를 보여주기 위한 것이다. 실제 값은 기기에서 읽어야 한다.)

## 해석: 왜 Interaction Sounds OFF로 BT 연결음이 안 꺼지나

- 앱이 Stanmore II에 보낼 수 있는 사운드 명령은 `0x10/0x11` 하나(UI 기준)뿐이다.
  그 비트가 펌웨어에서 정확히 어떤 사운드를 끄는지는 스피커 펌웨어(QCC3008 계열)가 정하고, APK에는 정의가 없다.
- 이미 OFF를 보냈는데도 연결음이 남는다면, 그 소리는 이 `power` 플래그의 대상이 아니다.
- APK에서 시도해 볼 여지가 남은 것은 **숨겨진 `0x12`(Media Control sound OFF)** 하나다.
  앱이 Stanmore II에는 보내지 않지만, 프로토콜과 상태 필드(`[4]`)는 존재한다.
  이것이 BT 연결음을 포함하는지는 APK로 알 수 없고, 실제로 보내 보고 확인해야 한다.
- `0x12`까지 OFF로 보내도 연결음이 남으면, 앱과 BLE 수준에서는 끌 방법이 없다고 판단한다.
  APK 전체에 다른 사운드 관련 명령이 없기 때문이다. 그다음 단계는 펌웨어/NVRAM 쪽이다.

## 테스트 방법

### A. 코드 없이 (Android, nRF Connect 앱)
1. Marshall 앱을 완전히 종료한다. 스피커 BLE 연결을 하나만 허용할 수 있기 때문이다.
2. nRF Connect에서 스캔한 뒤 Stanmore II에 Connect한다.
3. Service `0000FE8F` → Characteristic `4446CF5F-…`를 찾는다.
4. Read로 현재 상태를 확인한다. 4번째 바이트가 power, 5번째가 media다.
5. Write → BYTE / ByteArray `12`를 보낸다. 다시 Read해서 5번째 바이트가 `00`이 됐는지 확인한다.
6. BT 기기를 한 번 연결·해제해서 연결음이 사라졌는지 확인한다.
7. 되돌리려면 `13`을 보낸다(power는 `11`).

### B. PC (Python + bleak)
```
pip install bleak
python tools/stanmore2_sounds.py scan
python tools/stanmore2_sounds.py status <ADDRESS>
python tools/stanmore2_sounds.py set <ADDRESS> media off
python tools/stanmore2_sounds.py set <ADDRESS> power off
```

## 추가 확인: 다른 경로가 있는가

- **Interaction Sounds(Power)의 의미:** Stanmore II 화면의 라벨은 `sounds_screen_power` = "Power" 하나뿐이다.
  `0x10`이 끄는 소리의 범위는 APK에 정의되어 있지 않다(펌웨어가 결정한다).
  "Alerts include wear detection and power off" 문구(`sounds_and_prompts_section_footer_interaction_sounds`)는
  신형 BLE 기기 화면(`fragment_sounds_and_prompts`)용이고, Stanmore II 화면(`fragment_sounds`)에서는 쓰이지 않는다.
- **Qualcomm GAIA:** `com/qualcomm/qti/libraries/gaia/d.java`의 명령 이름 표에는
  `COMMAND_SET_TONE_CONFIGURATION(258)`, `COMMAND_SET_VOICE_PROMPT_CONTROL` 등이 있다.
  하지만 앱이 실제로 보내는 GAIA 명령은 OTA 관련(`TAGaiaOTAService`: 16385/16386 알림 등록, upgrade)뿐이다.
  GAIA OTA(`Feature.GAIA_OTA_UPDATE`)는 `M4/b.java`에서 OZZY에만 켜져 있고,
  Stanmore II는 `TYMPHANY_OTA_UPDATE`(characteristic `FA302D24-…`)를 쓴다.
  → 앱이 Stanmore II와 GAIA로 통신하는 코드는 없다.
- **Zound UI_SOUNDS(`Connection` 비트):** 서비스 `0000fccd-…`/`0000aa00-…`를 가진 기기에서만 쓰인다.
  Stanmore II가 이 서비스를 광고하는지는 APK로 알 수 없다. nRF Connect의 서비스 목록으로 확인할 수 있다(읽기만 하므로 위험 없음).
