# 작업 메모 (Claude용)

## 링크(인스타그램 릴스 등)를 받으면: "안 된다"고 하지 말고 끝까지 직접 확인할 것

사용자는 링크를 주면 Claude가 알아서 내용을 확인하길 원한다. 영상이나 스크린샷을 다시 올려달라고 하거나, 확인 못 했다고 먼저 말하지 말 것.

### 인스타그램 릴스 확인 방법 (실제로 성공한 방법)
1. `curl` / WebFetch는 소용없다. 로그인 안 한 요청에는 내용 없는 JS 껍데기 페이지만 온다. 크롤러 User-Agent로 위장하는 건 권한에서 막힌다. 하지 말 것.
2. **Playwright의 진짜 Chromium으로 페이지를 열고 `document.body.innerText`를 읽는다.** 로그인 안 해도 게시물 글(캡션), 작성자, 댓글이 나온다.
   ```js
   const {chromium}=require('playwright');
   const b=await chromium.launch(); const p=await b.newPage({viewport:{width:430,height:900}});
   await p.goto(URL,{waitUntil:'domcontentloaded',timeout:45000});
   await p.waitForTimeout(8000);
   console.log(await p.evaluate(()=>document.body.innerText.slice(0,4000)));
   ```
3. **댓글을 끝까지 읽는다.** 작성자가 댓글에 GitHub 링크나 파일 위치를 다는 경우가 많다. 링크가 잘려 보이면 GitHub에서 저장소를 검색해 찾는다(`gh api -X GET search/repositories -f q='user:<owner> <키워드>'`).
4. 찾은 공개 저장소는 `add_repo`를 거쳐(사용자 승인 필요) `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 ...`으로 받아서 README와 파일을 직접 읽고 정리한다.
5. 네트워크: 환경 허용 목록에 `www.instagram.com`은 추가해 두었다. 영상 파일 서버(`*.cdninstagram.com`, `scontent-*`)는 막혀 있어서 영상 자체는 못 받는다. 하지만 글과 댓글만으로도 보통 충분하다.

## 지난 기록: 렌티큘러 릴스 (instagram.com/reel/Dg70R1DomV0)
- alexandre_devaux가 올린 "3D 프린터로 렌티큘러 디스플레이 뽑기" 영상이다. 파일은 https://github.com/nosy-b/3d-printed-lenticular 에 있다.
- 0.8mm 노즐, 투명 PETG 두 층(0.24mm + 0.56mm)으로 뽑는 렌즈 시트이고 렌즈 간격은 약 1.23mm다. 모니터나 폰 화면 위에 올려서 쓴다.
- 이미지를 섞어 주는 도구는 `lenticular/index.html`이다. 이 렌즈 시트에 쓰려면 LPI 20.65, DPI에는 화면 PPI를 넣는다.

## 쇼핑몰 링크(쿠팡 등)를 받으면
- "못 열었다"로 시작하지 말 것. 찾은 정보부터 말한다.
- 쿠팡은 클라우드 서버 IP를 차단한다(브라우저로 열어도 Akamai "Access Denied"). 클라우드에서는 직접 열기를 반복하지 말 것.
- 대신 바로: (1) WebSearch에 allowed_domains=["coupang.com"]로 상품명/키워드를 검색해 상품명·옵션을 찾는다,
  (2) 같은 상품을 다른 쇼핑몰·공식 스토어·다나와에서 찾아 사양을 확인한다,
  (3) 사용자가 물은 핵심(예: "H2D에 맞나?")에 바로 답한다. 상품명에서 확인할 기준을 짧게 준다.
- 로컬 PC 세션이면 쿠팡이 막히지 않으니 브라우저로 직접 연다.
- 지난 기록: 쿠팡 상품 9526067920("밤부 0.8 노즐" 검색 2위). H2D에는 "H2/H2D/H2S/P2S용" 0.8 핫엔드만 맞는다(정품 FAH062). A1/X1/P1용은 안 맞는다.
