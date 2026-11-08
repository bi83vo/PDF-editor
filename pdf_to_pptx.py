import fitz  # PyMuPDF
from pptx import Presentation
from pptx.util import Inches, Pt  # Pt（ポイント）を追加
import io
import os

def pdf_to_pptx(pdf_path, pptx_path):
    # 1. PowerPointプレゼンテーションの新規作成
    prs = Presentation()
    
    # 2. PDFファイルを開く
    if not os.path.exists(pdf_path):
        print(f"エラー: ファイルが見つかりません -> {pdf_path}")
        return

    pdf_document = fitz.open(pdf_path)
    total_pages = len(pdf_document)
    print(f"変換開始: {pdf_path} ({total_pages} ページ)")

    # 【修正点】PDFの最初のページからサイズを取得し、スライドのサイズに設定
    if total_pages > 0:
        first_page = pdf_document.load_page(0)
        # PDFのサイズ（ポイント単位）を取得
        pdf_width_pt = first_page.rect.width
        pdf_height_pt = first_page.rect.height
        
        # PowerPointのスライドサイズに適用
        prs.slide_width = Pt(pdf_width_pt)
        prs.slide_height = Pt(pdf_height_pt)
        print(f"  -> スライドサイズをPDFに合わせて設定しました（{pdf_width_pt:.1f} x {pdf_height_pt:.1f} ポイント）")

    # 各ページの処理
    for page_num in range(total_pages):
        page = pdf_document.load_page(page_num)
        
        # 高解像度でページを画像化 (DPI=300相当)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
        img_data = pix.tobytes("png")
        
        # 画像をバイナリストリームとして扱う
        img_stream = io.BytesIO(img_data)
        
        # 3. PPTスライドの追加 (6番は白紙レイアウト)
        slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(slide_layout)
        
        # 4. 画像を配置
        # スライドサイズがPDFと一致しているため、位置を(0,0)にしてスライドの幅・高さで配置
        left = top = Pt(0)
        slide.shapes.add_picture(img_stream, left, top, width=prs.slide_width, height=prs.slide_height)
        
        print(f"  - {page_num + 1} / {total_pages} ページ目を処理中...")

    # 5. 保存
    prs.save(pptx_path)
    pdf_document.close()
    print(f"\n変換が完了しました！ 保存先: {pptx_path}")

# 実行
if __name__ == "__main__":
    # 変換したいPDFのファイル名に変更してください
    input_pdf = "sample.pdf"  
    output_pptx = "output_presentation_fixed.pptx"
    
    try:
        pdf_to_pptx(input_pdf, output_pptx)
    except Exception as e:
        # エラーの詳細を表示
        import traceback
        traceback.print_exc()