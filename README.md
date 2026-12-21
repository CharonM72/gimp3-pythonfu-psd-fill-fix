# gimp3-pythonfu-psd-fill-fix
# English
A GIMP 3 Python-Fu script that fixes washed-out, strangely colored Dodge layers in imported Photoshop (.psd / .psb) files.

GIMP imports Photoshop's Color Dodge and Linear Dodge layers using its newer layer modes, which do not cap the result at white before applying transparency, as Photoshop does. Soft, semi-transparent strokes (such as highlights) can blow out badly. This script reads the original PSD and switches those layers to GIMP's **legacy** Dodge and Addition modes, which behave much more like Photoshop.

GIMP's PSD importer also ignores Photoshop's **Fill** slider. The script reads the Fill values from the PSD and applies them.

### Key Features
- Fixes imported Color Dodge and Linear Dodge layers while keeping them as Dodge layers.

- Applies Photoshop Fill values that GIMP drops on import.

- Optional fallback: simply switch all Dodge layers to Overlay.

- Shows a list of what it found and changed.

### Requirements
- GIMP 3.x. Confirmed working on GIMP 3.2.0 RC3; other versions are untested.

- The original .psd / .psb file.

### Limitations
- With the legacy modes, Dodge paint does not show over fully transparent areas. This can also affect isolated (non-Pass Through) layer groups.

- Layers are matched to the PSD by name and stacking order. Run the script on a freshly imported file, before renaming, reordering or editing layers.

- Fill handling has not yet been tested on a real artwork in GIMP. It is approximate for groups, text and other non-raster layers, and for Vivid Light and Linear Light.

- Applying Fill can change layer pixels or opacity. Keep your original file.

### How to Use
1. Place `psd_fill_fix.py` into a folder named `psd_fill_fix` inside your GIMP plug-ins folder:  
**Windows:**  
C:\Users\\[yourname]\AppData\Roaming\GIMP\3.2\plug-ins\psd_fill_fix  
**Linux:**  
~/.config/GIMP/3.2/plug-ins/psd_fill_fix/  
**macOS:**  
~/Library/Application Support/GIMP/3.2/plug-ins/psd_fill_fix/

    On Linux and macOS, also make the script executable (`chmod +x psd_fill_fix.py`). For other GIMP versions, adjust the version number in the path.

2. Restart GIMP and open your PSD file.

3. Run **Filters > Fix PSD Fill / Dodge Layers...**

4. Set the options and click OK:
    - **Original PSD**: leave blank to use the imported file. Select it manually if you are working from a saved .xcf.
    - **Also fix Fill on non-Dodge layers**: on by default.
    - **Fallback: just switch Dodge layers to Overlay**: off by default. Use it only if the normal fix does not look right. Fill is not applied in this mode.

### License
GPL-3.0-or-later. See [LICENSE](LICENSE).
Made primarily by Claude under my direction.

## 日本語
gimp3-pythonfu-psdfillfix

読み込んだPhotoshopファイル（.psd / .psb）で、覆い焼きレイヤーが白飛びしたり、おかしな色になったりする問題を修正する、GIMP 3用のPython-Fuスクリプトです。

GIMPは、Photoshopの「覆い焼きカラー」と「覆い焼き（リニア）- 加算」を新しいレイヤーモードとして読み込みます。これらのモードは、Photoshopとは異なり、透明度を適用する前に計算結果を白で打ち切りません。そのため、柔らかい半透明の筆跡（ハイライトなど）が激しく白飛びすることがあります。このスクリプトは元のPSDを読み取り、該当するレイヤーを、Photoshopにより近い動作をするGIMPの**レガシー**版の覆い焼き・加算モードに切り替えます。

また、GIMPのPSD読み込みは、Photoshopの「**塗り**」の値を無視します。このスクリプトはPSDから塗りの値を読み取って適用します。

### 主な機能
- 覆い焼きレイヤーのまま、表示の崩れを修正します。

- 読み込み時に失われる「塗り」の値を適用します。

- 代替オプション：すべての覆い焼きレイヤーを「オーバーレイ」に切り替えることもできます。

- 検出・変更した内容を一覧で表示します。

### 必要な環境
- GIMP 3.x（GIMP 3.2.0 RC3で動作確認済み。その他のバージョンは未確認です）。

- 元の.psd / .psbファイル。

### 制限事項
- レガシーモードでは、完全に透明な部分の上にある覆い焼きの描画は表示されません。「通過」ではないレイヤーグループでも影響が出る場合があります。

- レイヤーは名前と重なり順でPSDと照合します。ファイルを読み込んだ直後、レイヤーの名前変更・並べ替え・編集をする前に実行してください。

- 「塗り」の処理は、GIMP上で実際の作品を使ったテストをまだ行っていません。グループ、テキストなどのラスター以外のレイヤー、および「ビビッドライト」「リニアライト」では近似的な結果になります。

- 「塗り」を適用すると、レイヤーのピクセルまたは不透明度が変更されます。元のファイルは保管してください。

### 使用方法
1. GIMPのplug-insフォルダー内に`psd_fill_fix`というフォルダーを作り、`psd_fill_fix.py`を配置します：  
**Windows:**  
C:\Users\\[ユーザーネーム]\AppData\Roaming\GIMP\3.2\plug-ins\psd_fill_fix  
**Linux:**  
~/.config/GIMP/3.2/plug-ins/psd_fill_fix/  
**macOS:**  
~/Library/Application Support/GIMP/3.2/plug-ins/psd_fill_fix/

    LinuxとmacOSでは、スクリプトに実行権限を付けてください（`chmod +x psd_fill_fix.py`）。他のバージョンのGIMPでは、パス内のバージョン番号を読み替えてください。

2. GIMPを再起動し、PSDファイルを開きます。

3. メニューの **Filters（フィルター）> Fix PSD Fill / Dodge Layers...** を実行します。

4. オプションを設定してOKを押します（項目名は英語で表示されます）：
    - **Original PSD**：空欄の場合は、読み込んだファイルを使用します。保存した.xcfで作業している場合は、手動で選択してください。
    - **Also fix Fill on non-Dodge layers**：覆い焼き以外のレイヤーにも「塗り」を適用します（初期設定：オン）。
    - **Fallback: just switch Dodge layers to Overlay**：覆い焼きレイヤーをオーバーレイに切り替えます（初期設定：オフ）。通常の修正で正しく表示されない場合のみ使用してください。このモードでは「塗り」は適用されません。

### ライセンス
GPL-3.0-or-later。[LICENSE](LICENSE)をご覧ください。
主にクロードが、私の指導のもとで制作しました。