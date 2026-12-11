PY := python3

.PHONY: help gate bodhi verify test-core manifest home wall patterns repro8 repro6 baseline boards e2e package

help:
	@echo "gate      发布闸门：八道判据一次跑完（CI 同款）"
	@echo "verify    静态校验整个仓库（不需要浏览器）"
	@echo "test-core 内核契约测试（剖面/投影/接缝/展平/内嵌）"
	@echo "home      重出葫芦封面 + 总站首页 index.html（缩略图现压内嵌）"
	@echo "wall      重生成三十卷谱系墙"
	@echo "bodhi     重出菩提無礙壺（STL/OBJ/三视图/3D 页，见 cases/bodhi/README.md)"
	@echo "manifest  重生成 MANIFEST.json（--check 只比对）"
	@echo "repro8    从参考图重跑八方梅瓶（正8棱）"
	@echo "repro6    从参考图重跑六方瓶（正6棱）"
	@echo "baseline  一键复现 v12 三档基线"
	@echo "boards    重生成棱角原型、压力测试对照板、V13 对照板"
	@echo "e2e       Playwright 浏览器终验（需 playwright install chromium）"
	@echo "package   打包为 zip（排除缓存与 build）"

gate:
	$(PY) scripts/gate.py

verify:
	$(PY) tests/verify_repo.py

test-core:
	$(PY) tests/test_core.py

home:
	$(PY) scripts/mkhulu_cover.py
	$(PY) scripts/mkhome.py

bodhi:
	@echo "菩提無礙壺采用用户版 TEA-01（cases/bodhi/01_单纯壶版.html，自检 65/65）"
	@echo "本仓不重生成该页；OBJ 由页面 S 键导出：cases/bodhi/02_模型.obj"

wall:
	$(PY) scripts/mkwall.py

manifest:
	$(PY) scripts/mkmanifest.py

repro8:
	$(PY) src/adapt_v13.py --ref assets/references/P1_八方梅瓶.jpg --n 8 --out build/八方
	$(PY) src/build_v13.py --out build/八方 --name 八方梅瓶 --html repro_八方.html

repro6:
	$(PY) src/adapt_v13.py --ref assets/references/P2_六方瓶.jpg --n 6 --out build/六方
	$(PY) src/build_v13.py --out build/六方 --name 六方瓶 --html repro_六方.html

baseline:
	$(PY) src/run_adapter.py --ref assets/references/baseline_参考图.jpg

boards:
	$(PY) src/facet_proto.py
	$(PY) src/board.py
	$(PY) src/make_board_v13.py

e2e:
	$(PY) tests/e2e_browser.py --html examples/八方梅瓶_突破版3D.html

package:
	$(PY) -c "import os,zipfile;r=os.getcwd();o=os.path.join(os.path.dirname(r),'aether-vessel-adapter.zip');z=zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED);[z.write(os.path.join(dp,f),os.path.relpath(os.path.join(dp,f),r)) for dp,dns,fns in os.walk(r) if not any(x in dp for x in ('__pycache__','.git','/build')) for f in fns if not f.endswith(('.pyc','.zip'))];z.close();print(o)"
