# PDF-editor & PDF-to-PPTX

外部のオンラインサービスへファイルをアップロードすることなく、手元のローカル環境だけで完結して操作できる Python 製デスクトップ PDF 編集ツール（`pdf_editor.py`）と、PDF の各ページを高解像度画像化して PowerPoint スライドへ変換するスクリプト（`pdf_to_pptx.py`）です。

## 収録ツール

### 1. `pdf_editor.py`（GUI PDF・画像編集ツール）
- **技術要素**: `Python` / `Tkinter` / `PyMuPDF (fitz)` / `pypdf` / `Pillow`
- **リアルタイムページプレビュー**: PyMuPDF で各ページをレンダリングし、編集対象を確認しながら直感的に操作できます。
- **ページ・文書操作**:
  - 複数 PDF ファイルや画像ファイルの読み込み・追加結合
  - ページ単位の上下並び替え・左右90度回転・削除・特定ページ抽出・PDF分割保存
  - パスワード保護の設定（暗号化保存）および解除

### 2. `pdf_to_pptx.py`（PDF → PowerPoint 変換スクリプト）
- **技術要素**: `PyMuPDF (fitz)` / `python-pptx`
- **元ページの縦横比をそのまま保持**: 1ページ目のサイズをポイント単位（`Pt`）で取得して PowerPoint 側のスライドサイズへ直接適用し、文字化けやレイアウト崩れを起こさず高解像度（`Matrix(2, 2)`）で各スライドへ配置します。

## セットアップ・起動

```bash
git clone https://github.com/sp9r/PDF-editor.git
cd PDF-editor
pip install -r requirements.txt
```

GUI エディタの起動:

```bash
python pdf_editor.py
```

PDF → PPTX 変換スクリプトの実行（`pdf_to_pptx.py` 内の入出力ファイル名を指定）:

```bash
python pdf_to_pptx.py
```

## ライセンス

MIT License（[LICENSE](./LICENSE)）
