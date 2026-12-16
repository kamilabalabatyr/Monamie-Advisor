"""Shared CSS of the MonAmie app (desktop and phone)."""
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Manrope:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family: 'Manrope', system-ui, sans-serif;}
[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 1.2rem; max-width: 1320px;}
[data-testid="stSidebar"] {background: #FBF7FA; border-right: 1px solid #F1E7EF;}
h1, h2, h3, .ma-serif {font-family: 'Cormorant Garamond', Georgia, serif !important; letter-spacing: .2px;}

/* top bar */
.ma-word {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 2rem; font-weight: 700; color: #1E1A22;
          letter-spacing: 3px; line-height: 1;}
.ma-word small {display: block; font-family: 'Manrope', sans-serif; font-size: .7rem; letter-spacing: 2.5px;
                color: #9A8CA0; font-weight: 600; margin-top: 4px; text-transform: uppercase;}

/* hero video banner */
.ma-hero {position: relative; border-radius: 30px; overflow: hidden; height: 360px; margin: 6px 0 22px;
          background: linear-gradient(100deg, #F3ECF8 0%, #E3D3EF 34%, #D9C2E6 60%, #EBCFDB 100%);}
.ma-hero video {position: absolute; top: 0; right: 0; width: 70%; height: 100%; object-fit: cover; object-position: 50% 40%;
          -webkit-mask-image: linear-gradient(90deg, transparent 0%, #000 24%); mask-image: linear-gradient(90deg, transparent 0%, #000 24%);}
.ma-hero .txt {position: absolute; left: 44px; top: 50%; transform: translateY(-50%); max-width: 36%;}
.ma-hero .kick {font-size: .72rem; letter-spacing: 2.4px; text-transform: uppercase; color: #8A5F86; font-weight: 700;}
.ma-hero h1 {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 3.3rem; line-height: 1.02; margin: 10px 0 10px;
          color: #22182A; font-weight: 600; padding: 0; white-space: nowrap;}
.ma-hero p {color: #4A3E52; font-size: 1rem; line-height: 1.5; margin: 0 0 16px;}
.ma-badge {display: inline-block; background: rgba(255,255,255,.85); border-radius: 999px; padding: 5px 12px;
          font-size: .76rem; font-weight: 600; color: #4A3E52; margin: 0 6px 6px 0; box-shadow: 0 2px 10px rgba(120,80,140,.08);}

/* chat panel */
.st-key-chatpanel {background: linear-gradient(165deg, #EFE5FA 0%, #FAEFF5 52%, #FFF1E9 100%);
          border-radius: 30px; padding: 22px 24px 14px;}
.ma-chathead {display: flex; align-items: center; gap: 12px; padding-bottom: 14px; margin-bottom: 6px;
          border-bottom: 1px solid rgba(160,120,170,.18);}
.ma-chathead img {width: 52px; height: 52px; border-radius: 50%; object-fit: cover; border: 2px solid #fff;
          box-shadow: 0 4px 14px rgba(150,100,160,.25);}
.ma-chathead b {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.5rem; color: #22182A; display: block; line-height: 1;}
.ma-chathead span {font-size: .8rem; color: #7E6E86;}
.ma-dot {display: inline-block; width: 8px; height: 8px; background: #3BB273; border-radius: 50%; margin-right: 6px;}

[data-testid="stChatMessage"] {background: transparent !important; padding: 4px 0; gap: 10px;}
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {background: #fff; border-radius: 22px 22px 22px 6px;
          padding: 12px 16px 6px; box-shadow: 0 4px 18px rgba(130,90,150,.08); flex: 0 1 auto; max-width: 86%;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {justify-content: flex-end !important;}
[data-testid="stChatMessageAvatarUser"] {display: none;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
          background: #1C1720; color: #fff; border-radius: 22px 22px 6px 22px; margin: 0 0 0 auto !important; max-width: 75%;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p {color: #fff;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stCaptionContainer"] p {color: rgba(255,255,255,.55);}
[data-testid="stChatMessage"] > img, [data-testid="stChatMessage"] > div:first-child img {width: 40px; height: 40px;
          border-radius: 50% !important; border: 2px solid #fff; box-shadow: 0 3px 10px rgba(150,100,160,.22); object-fit: cover;}
[data-testid="stCaptionContainer"] p {font-size: .72rem;}

.ma-typing {display: inline-flex; gap: 4px; margin-right: 8px; vertical-align: middle;}
.ma-typing i {width: 7px; height: 7px; border-radius: 50%; background: #C79BD3; animation: ma-b 1.2s infinite ease-in-out;}
.ma-typing i:nth-child(2) {animation-delay: .15s;} .ma-typing i:nth-child(3) {animation-delay: .3s;}
@keyframes ma-b {0%, 80%, 100% {transform: translateY(0); opacity: .45;} 40% {transform: translateY(-5px); opacity: 1;}}
.ma-muted {color: #8A7C90; font-size: .84rem;}

/* language switch and toolbar */
[data-testid="stAppDeployButton"] {display: none;}
.st-key-langbar {justify-content: flex-end;}
.st-key-langbar button {min-height: 34px; padding: 2px 14px; border-radius: 999px; font-size: .8rem; letter-spacing: 1px;}
.st-key-langbar button[kind="primary"] {background: #22182A; border-color: #22182A;}

/* suggestion chips */
[data-testid="stBaseButton-pills"] {background: #fff !important; border: 1px solid rgba(170,130,180,.18) !important;
          border-radius: 999px !important; box-shadow: 0 2px 10px rgba(130,90,150,.07); color: #3B3042 !important;}
[data-testid="stBaseButton-pills"]:hover {border-color: #C79BD3 !important;}

/* product cards */
[class*="st-key-pc_"] {background: #fff; border-radius: 22px; padding: 12px 12px 14px; gap: 6px;
          box-shadow: 0 6px 22px rgba(130,90,150,.10);}
.pc-img {position: relative; height: 150px; border-radius: 16px; background-size: contain, cover;
          background-repeat: no-repeat; background-position: center;}
.pc-badge {position: absolute; top: 8px; left: 8px; background: #1C1720; color: #fff; font-size: .7rem; font-weight: 700;
          border-radius: 999px; padding: 3px 9px;}
[class*="st-key-pc_"] {position: relative;}
[class*="st-key-favwrap_"] {position: absolute; top: 14px; right: 16px; z-index: 3; width: auto !important;}
[class*="st-key-favwrap_dlg"] {position: static;}
[class*="st-key-fav_"] button {color: #C2185B; min-height: 0; padding: 0 4px;}
[class*="st-key-fav_"] button p {font-size: 1.45rem; line-height: 1;}
[class*="st-key-det_"] button {color: #6B5B73; font-size: .8rem; min-height: 0; padding: 0;}
.pd-img {height: 320px;}
.pd-title {font-family: 'Cormorant Garamond', serif; font-weight: 700; font-size: 1.7rem; line-height: 1.15; color: #22182A;}
.pc-brand {font-size: .68rem; letter-spacing: 1.6px; text-transform: uppercase; color: #8A7C90; font-weight: 700; margin-top: 8px;}
.pc-title {font-weight: 600; color: #22182A; font-size: .9rem; line-height: 1.3; min-height: 2.35rem;
          display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;}
.pc-sub {font-size: .74rem; color: #9A8CA0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.pc-price {margin-top: 6px; font-size: 1.02rem; font-weight: 700; color: #22182A;}
.pc-price s {color: #A99BAE; font-weight: 500; font-size: .82rem; margin-left: 6px;}
.pc-stock {font-size: .72rem; color: #7E6E86; margin-bottom: 14px;}
.pc-stock.low {color: #C2185B;}

/* buttons */
.stButton button, .stFormSubmitButton button {border-radius: 999px; font-weight: 600;}

/* right-hand cards */
[class*="st-key-side_"] {background: #fff; border: 1px solid #F1E6EF; border-radius: 24px; padding: 18px 18px 16px;}
.ma-chip {display: inline-block; padding: 3px 11px; border-radius: 999px; background: #F6ECF7; color: #6E4A7A;
          font-size: .76rem; margin: 3px 4px 3px 0; white-space: nowrap; font-weight: 500;}
.ma-chip.peach {background: #FFF0E8; color: #9A5A3C;}
.ma-avatar {width: 46px; height: 46px; border-radius: 50%; background: linear-gradient(135deg, #CDB2EA, #F7C8C9);
          color: #fff; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; margin-right: 12px;}
.ma-row {display: flex; align-items: center;}
.ma-item {display: flex; justify-content: space-between; gap: 10px; padding: 7px 0; border-bottom: 1px solid #F4ECF2; font-size: .85rem;}
.ma-item:last-child {border-bottom: none;}
.ma-item .ma-muted, .ma-item b {white-space: nowrap;}
.ma-side-title {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.3rem; font-weight: 600; color: #22182A; margin-bottom: 6px;}
.ma-disclaimer {font-size: .72rem; color: #9A8CA0; text-align: center; margin-top: 6px;}
.ma-pagehead h1 {font-size: 2.6rem; margin: 0; padding: 0; color: #22182A;}
.ma-pagehead p {color: #7E6E86; margin: 2px 0 18px;}
[data-testid="stMetric"] {background: #FBF6FA; border-radius: 18px;}

/* final exam: login, shop, orders, staff and manager screens */
.st-key-loginbox {max-width: 460px; margin: 4vh auto 0; background: linear-gradient(165deg, #EFE5FA 0%, #FAEFF5 55%, #FFF1E9 100%);
          border-radius: 30px; padding: 30px 30px 18px;}
.st-key-loginbox img.ami {width: 96px; height: 96px; border-radius: 50%; object-fit: cover; border: 3px solid #fff;
          box-shadow: 0 6px 18px rgba(150,100,160,.25); display: block; margin: 0 auto 10px;}
.ma-center {text-align: center;}
.ma-promo {background: linear-gradient(100deg, #22182A, #5B2A55); color: #fff; border-radius: 20px; padding: 14px 20px;
          margin: 4px 0 18px; font-size: .92rem;}
.ma-promo b {color: #F7C8DE;}
.ma-track {display: flex; align-items: flex-start; gap: 0; margin: 12px 0 6px;}
.ma-step {flex: 1; text-align: center; position: relative; font-size: .74rem; color: #A99BAE;}
.ma-step .dot {width: 22px; height: 22px; border-radius: 50%; background: #EFE7F2; margin: 0 auto 6px; position: relative; z-index: 1;
          line-height: 22px; color: #fff; font-size: .7rem; font-weight: 700;}
.ma-step::before {content: ''; position: absolute; top: 11px; left: -50%; width: 100%; height: 3px; background: #EFE7F2;}
.ma-step:first-child::before {display: none;}
.ma-step.done {color: #22182A; font-weight: 600;}
.ma-step.done .dot {background: #C2185B;}
.ma-step.done::before {background: #C2185B;}
.ma-status {display: inline-block; padding: 3px 11px; border-radius: 999px; font-size: .74rem; font-weight: 700;
          background: #F6ECF7; color: #6E4A7A;}
.ma-status.new {background: #FFF4D6; color: #8A6200;} .ma-status.paid {background: #E3F0FF; color: #1B4F8A;}
.ma-status.packing {background: #F6ECF7; color: #6E4A7A;} .ma-status.shipped {background: #FFF0E8; color: #9A5A3C;}
.ma-status.delivered {background: #E5F4E4; color: #22683A;} .ma-status.cancelled {background: #F1F1F1; color: #6B6B6B;}
[class*="st-key-card_"] {background: #fff; border: 1px solid #F1E6EF; border-radius: 22px; padding: 16px 18px;}
.ma-alert {background: #FFF1F1; border: 1px solid #F5C2C7; color: #8A1C2B; border-radius: 18px; padding: 12px 16px; margin-bottom: 12px;}
.ma-ok {background: #EEF8EE; border: 1px solid #BFE3C3; color: #22683A; border-radius: 18px; padding: 12px 16px; margin-bottom: 12px;}
.ma-decision {background: #F3ECF8; border-radius: 20px; padding: 14px 18px; font-size: .9rem; color: #22182A;}

/* phones: everything stacks into one column */
@media (max-width: 640px) {
  .block-container {padding-left: .8rem; padding-right: .8rem; padding-top: 2.6rem;}
  .ma-hero {height: 230px; border-radius: 22px;}
  .ma-hero video {width: 100%; opacity: .5; -webkit-mask-image: none; mask-image: none;}
  .ma-hero .txt {left: 18px; max-width: 86%;}
  .ma-hero h1 {font-size: 2.2rem; white-space: normal;}
  .ma-hero p {font-size: .86rem;}
  .st-key-chatpanel {padding: 14px 12px 10px; border-radius: 22px;}
  [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {max-width: 100%;}
  .ma-word {font-size: 1.5rem;}
  .pc-img {height: 130px;}
  .st-key-loginbox {padding: 22px 18px 12px; margin-top: 1vh;}
}
</style>
"""
