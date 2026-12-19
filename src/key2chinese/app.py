"""Streamlit graphical interface for Key2Chinese.

Run with::

    python -m streamlit run src/key2chinese/app.py

The interface works offline: the input is processed locally and nothing is
uploaded to a third-party service.
"""

from __future__ import annotations

import streamlit as st

from key2chinese.view import build_view, to_json, to_txt

KIND_LABELS = {
    "syllable": "拼音",
    "digit": "数字",
    "punct": "标点",
    "whitespace": "空白",
    "hanzi": "汉字",
    "opaque": "不透明序列",
    "unknown": "无法识别",
}


def _token_rows(result: dict) -> list[dict]:
    rows: list[dict] = []
    for token in result["tokens"]:
        flags: list[str] = []
        if token["undecoded"]:
            flags.append("⚠️ 无法解码")
        if token["speculative"]:
            flags.append("❓ 推测")
        if token["word_supported"]:
            flags.append("✅ 词支持")
        rows.append(
            {
                "位置": f"{token['source_start']}-{token['source_end']}",
                "类型": KIND_LABELS.get(token["kind"], token["kind"]),
                "拼音/原文": token["syllable"] or token["text"],
                "汉字": token["hanzi"] or "",
                "汉字候选": "、".join(token["hanzi_candidates"]),
                "拼音置信度": token["pinyin_confidence"],
                "汉字置信度": token["hanzi_confidence"],
                "标记": " ".join(flags),
                "说明": token["note"],
            }
        )
    return rows


def main() -> None:
    st.set_page_config(page_title="Key2Chinese 中文输入解码器", layout="wide")
    st.title("Key2Chinese 中文输入解码器")
    st.caption(
        "离线本地解码：原文不会上传第三方。所有结果均为竞争性假设，推测汉字已显式标注。"
    )

    left, right = st.columns([1, 1])

    with left:
        raw = st.text_area("粘贴原始乱码", height=320, placeholder=(
            "例如：\n1 2 3 1 5 9\nv v v v v v v v\nd d i y i g e e\nz z h u t i"
        ))
        decode_clicked = st.button("开始解码", type="primary")
        if st.button("填入示例"):
            raw = (
                "1 2 3 1 5 9\n"
                "v v v v v v v v\n"
                "d d i y i g e e\n"
                "z z h u t i\n"
                "h u i z z z o u"
            )
            st.session_state["raw"] = raw
            st.rerun()

    if decode_clicked and raw.strip():
        st.session_state["view"] = build_view(raw)

    view = st.session_state.get("view")
    if not view:
        with right:
            st.info("在左侧粘贴乱码后点击「开始解码」。")
        return

    results = {item["hypothesis"]: item for item in view["results"]}
    with right:
        options = list(results.keys())
        default_index = options.index("join_collapse_all") if "join_collapse_all" in options else 0
        selected = st.selectbox("解码策略", options, index=default_index)
        result = results[selected]

        st.subheader("复原结果")
        st.code(result["best_text"], language="text")

        col1, col2, col3 = st.columns(3)
        col1.metric("拼音片段", result["syllable_count"])
        col2.metric("词支持", result["word_supported_count"])
        col3.metric("推测片段", result["speculative_count"])

        st.markdown("### 多候选对比")
        st.dataframe(view["comparison"], width="stretch", hide_index=True)

        st.markdown("### 逐段对照")
        st.dataframe(
            _token_rows(result),
            width="stretch",
            hide_index=True,
        )

        anomaly = view["anomaly"]
        st.markdown("### 异常编码分析")
        summary = anomaly["summary"]
        st.write(
            f"区域 {summary['region_count']} 个　"
            f"异质：{'是' if summary['heterogeneous'] else '否'}　"
            f"主导类型：{summary['dominant_kind']}　"
            f"c/v 字符：{summary['cv_char_count']}　"
            f"零散字母：{summary['stray_letter_count']}　"
            f"数字字符：{summary['digit_char_count']}　"
            f"符号字符：{summary['symbol_char_count']}"
        )
        profile = anomaly.get("letter_profile") or {}
        if profile.get("frequency"):
            st.caption("零散字母频次（非 c/v，按出现次数排序）")
            st.dataframe(
                [
                    {"字母": ch, "次数": count}
                    for ch, count in profile["frequency"].items()
                ],
                width="stretch",
                hide_index=True,
            )
        st.dataframe(
            [
                {"类型": region["kind"], "内容": region["text"], "说明": region["note"]}
                for region in anomaly["regions"]
            ],
            width="stretch",
            hide_index=True,
        )

        st.markdown("### 导出")
        st.download_button(
            "导出 TXT",
            data=to_txt(view, selected).encode("utf-8"),
            file_name="key2chinese_report.txt",
            mime="text/plain",
        )
        st.download_button(
            "导出 JSON",
            data=to_json(view).encode("utf-8"),
            file_name="key2chinese_report.json",
            mime="application/json",
        )


if __name__ == "__main__":
    main()
