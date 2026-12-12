from yuho_rag.ingest.normaliser import normalise_text


def test_joins_wrapped_japanese_line():
    assert normalise_text("入\n手し得る情報") == "入手し得る情報"


def test_keeps_break_before_list_marker():
    text = "以下のとおりです。\n・意志：「これをやりたい」"
    assert normalise_text(text) == "以下のとおりです。\n・意志:「これをやりたい」"


def test_keeps_break_before_numbered_list_markers_before_nfkc():
    text = "項目は次のとおりです。\n①研究開発\n（２）設備投資\n３．その他"
    assert normalise_text(text) == "項目は次のとおりです。\n1研究開発\n(2)設備投資\n3.その他"


def test_does_not_split_mid_sentence_quote_wrap():
    text = "当社は今期\n「クリエイティブ・エンタテインメント」\nを推進します。"
    assert normalise_text(text) == "当社は今期「クリエイティブ・エンタテインメント」を推進します。"


def test_keeps_break_before_quote_after_sentence_end():
    text = "方針は以下のとおりです。\n「意志」を重視します。"
    assert normalise_text(text) == "方針は以下のとおりです。\n「意志」を重視します。"


def test_keeps_break_after_sentence_end():
    assert normalise_text("第一文です。\n第二文です。") == "第一文です。\n第二文です。"


def test_preserves_blank_line_paragraph_break():
    text = "第一段落です。\n\n\n第二段落です。"
    assert normalise_text(text) == "第一段落です。\n\n第二段落です。"


def test_keeps_space_between_latin_words():
    assert normalise_text("Creative\nEntertainment") == "Creative Entertainment"


def test_keeps_space_between_wrapped_ascii_alnum_and_punctuation():
    assert normalise_text("IFRS\n16") == "IFRS 16"
    assert normalise_text("Sony,\nInc.") == "Sony, Inc."
    assert normalise_text("FY2025\nEBITDA") == "FY2025 EBITDA"
    assert normalise_text("foo-\nbar") == "foo-bar"


def test_strips_space_around_japanese_characters():
    assert normalise_text("当 第 四半期 のEBITDA margin は") == "当第四半期のEBITDA marginは"


def test_collapses_multiple_ascii_spaces_and_tabs():
    assert normalise_text("UFJ   123\t\tEBITDA   margin") == "UFJ 123 EBITDA margin"


def test_strips_fullwidth_space_in_japanese():
    assert normalise_text("営業　利益") == "営業利益"


def test_fullwidth_folded():
    assert normalise_text("ＵＦＪ\u3000１２３") == "UFJ 123"


def test_triangle_kept():
    assert normalise_text("△ ３２６，８６５") == "△326,865"


def test_strips_invisible_characters_and_handles_empty():
    assert normalise_text("\ufeff営業\u200b利益") == "営業利益"
    assert normalise_text("  \n \u3000 \n ") == ""


def test_decimal_at_line_start_is_not_a_list_marker():
    assert normalise_text("前年比で\n3.5％増加しました。") == "前年比で3.5%増加しました。"
    assert normalise_text("増加率は\n２．５倍") == "増加率は2.5倍"


def test_heading_line_is_not_joined_to_previous_prose():
    out = normalise_text("に関する事項\n３【事業等のリスク】")
    assert out == "に関する事項\n3【事業等のリスク】"


def test_heading_is_not_fused_with_following_body():
    assert normalise_text("第1【企業の概況】\n当社は") == "第1【企業の概況】\n当社は"
    text = "第二部【提出会社の保証会社等の情報】\n該当事項はありません。"
    assert normalise_text(text) == text


def test_wrapped_prose_starting_with_dai_number_is_joined():
    assert normalise_text("当社は\n第3四半期において") == "当社は第3四半期において"
