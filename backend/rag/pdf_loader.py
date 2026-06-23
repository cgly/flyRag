"""PDF 解析：基于 opendataloader-pdf（底层 Java），将 PDF 提取为纯文本。

opendataloader 的 convert() 把结果写入 output_dir，故这里用临时目录中转：
写入上传的 PDF → 调 convert 生成 .txt → 读回文本 → 清理临时目录。
"""
import os
import glob
import tempfile

# 确保子进程能找到 JDK（macOS 上 java 可能不在默认 PATH 的 JAVA_HOME）
if not os.environ.get("JAVA_HOME"):
    for base in ("/Library/Java/JavaVirtualMachines",):
        if os.path.isdir(base):
            # 取任意一个已安装 JDK 的 Home
            for d in sorted(os.listdir(base), reverse=True):
                home = os.path.join(base, d, "Contents", "Home")
                if os.path.isdir(home):
                    os.environ["JAVA_HOME"] = home
                    os.environ["PATH"] = os.path.join(home, "bin") + os.pathsep + os.environ.get("PATH", "")
                    break
            if os.environ.get("JAVA_HOME"):
                break


def extract_pdf_text(raw: bytes, filename: str = "document.pdf") -> str:
    """将 PDF 字节解析为纯文本。失败时抛出 RuntimeError。"""
    import opendataloader_pdf

    with tempfile.TemporaryDirectory() as tmp:
        in_path = os.path.join(tmp, "input.pdf")
        out_dir = os.path.join(tmp, "out")
        os.makedirs(out_dir, exist_ok=True)
        with open(in_path, "wb") as f:
            f.write(raw)

        try:
            opendataloader_pdf.convert(
                input_path=in_path,
                output_dir=out_dir,
                format="text",
                quiet=True,
                keep_line_breaks=True,
            )
        except Exception as e:
            raise RuntimeError(f"PDF 解析失败：{e}")

        # 读取生成的 .txt（opendataloader 以输入文件名命名输出）
        txt_files = glob.glob(os.path.join(out_dir, "**", "*.txt"), recursive=True)
        if not txt_files:
            raise RuntimeError("PDF 解析未产出文本，可能是扫描件或无文本层")

        parts = []
        for tf in txt_files:
            with open(tf, encoding="utf-8", errors="replace") as f:
                parts.append(f.read())
        text = "\n".join(parts).strip()

    if not text:
        raise RuntimeError("PDF 解析结果为空，可能是扫描件或无文本层")
    return text
