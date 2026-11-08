# PDF-editor & PDF-to-PPTX

Python製のシンプルなPDFページ編集GUIツール（`pdf_editor.py`）と、PDFの各ページを高解像度スライド（16:9 PowerPoint）に変換するスクリプト（`pdf_to_pptx.py`）です。

## 収録ツール
### 1. `pdf_editor.py`（GUI PDFエディタ）
- **ページプレビュー機能**: PyMuPDF（`fitz`）を用いたリアルタイムページプレビュー
- **ページ操作**: ページの並び替え、回転、削除、別PDFファイルの結合・挿入、分割保存

### 2. `pdf_to_pptx.py`（PDF → PowerPoint変換）
- PDFの各ページを300dpi相当の画像としてレンダリングし、16:9のPowerPointプレゼンテーション（`.pptx`）の中央へ余白付きで自動配置します。

## セットアップ
```bash
pip install -r requirements.txt
python pdf_editor.py
```
