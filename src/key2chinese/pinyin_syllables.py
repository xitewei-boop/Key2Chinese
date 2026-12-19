"""Offline Hanyu Pinyin syllable table (no tone marks).

The table contains the standard accepted Mandarin syllables written with ASCII
letters. It is deliberately self-contained: no dictionary package, no network
access, no third-party corpus is required for V0.2.

Notes:
- Syllables carrying ``ü`` are written with ``v`` here where traditional
  keyboard input does so (e.g. ``lv``, ``nv``); the engine treats ``v`` as
  ambiguous anyway because long ``v`` runs may belong to a separate code.
- This table models *legal* syllable shapes; it does not rank syllable
  frequency. Frequency-aware ranking is a later stage.
"""

from __future__ import annotations

_SYLLABLES_RAW = """
a ai an ang ao
ba bai ban bang bao bei ben beng bi bian biao bie bin bing bo bu
ca cai can cang cao ce cen ceng
cha chai chan chang chao che chen cheng chi chong chou chu chua chuai chuan chuang chui chun chuo
ci cong cou cu cuan cui cun cuo
da dai dan dang dao de dei den deng di dia dian diao die ding diu dong dou du duan dui dun duo
e ei en er
fa fan fang fei fen feng fo fou fu
ga gai gan gang gao ge gei gen geng gong gou gu gua guai guan guang gui gun guo
ha hai han hang hao he hei hen heng hong hou hu hua huai huan huang hui hun huo
ji jia jian jiang jiao jie jin jing jiong jiu ju juan jue jun
ka kai kan kang kao ke ken keng kong kou ku kua kuai kuan kuang kui kun kuo
la lai lan lang lao le lei leng li lia lian liang liao lie lin ling liu long lou lu lv luan lve lun luo
ma mai man mang mao me mei men meng mi mian miao mie min ming miu mo mou mu
na nai nan nang nao ne nei nen neng ni nian niang niao nie nin ning niu nong nou nu nv nuan nve nuo
o ou
pa pai pan pang pao pei pen peng pi pian piao pie pin ping po pou pu
qi qia qian qiang qiao qie qin qing qiong qiu qu quan que qun
ran rang rao re ren reng ri rong rou ru ruan rui run ruo
sa sai san sang sao se sen seng
sha shai shan shang shao she shei shen sheng shi shou shu shua shuai shuan shuang shui shun shuo
si song sou su suan sui sun suo
ta tai tan tang tao te teng ti tian tiao tie ting tong tou tu tuan tui tun tuo
wa wai wan wang wei wen weng wo wu
xi xia xian xiang xiao xie xin xing xiong xiu xu xuan xue xun
ya yan yang yao ye yi yin ying yo yong you yu yuan yue yun
za zai zan zang zao ze zei zen zeng
zha zhai zhan zhang zhao zhe zhei zhen zheng zhi zhong zhou zhu zhua zhuai zhuan zhuang zhui zhun zhuo
zi zong zou zu zuan zui zun zuo
"""

SYLLABLES: frozenset[str] = frozenset(
    token for token in _SYLLABLES_RAW.split() if token
)

"""
Tolerated keyboard-shorthand aliases.

Contamination may drop the leading ``y``/``w`` of a standalone vowel (``yi``
typed as ``i``, ``wu`` typed as ``u``). These are weak competing hypotheses,
not canonical spellings; the engine keeps the original fragment and records
the canonical syllable separately. ``v`` is deliberately excluded: it is
ambiguous between ``ü`` and a separate c/v code layer.
"""
SYLLABLE_ALIASES: dict[str, str] = {
    "i": "yi",
    "u": "wu",
}

"""Longest legal syllable length (e.g. ``zhuang`` = 6)."""
MAX_SYLLABLE_LEN: int = max(len(s) for s in SYLLABLES)


def is_alias_syllable(fragment: str) -> bool:
    """True when ``fragment`` is a tolerated bare-vowel shorthand."""
    return fragment.lower() in SYLLABLE_ALIASES


def canonical_syllable(fragment: str) -> str:
    """Resolve an alias to its canonical syllable; otherwise lowercased input."""
    lowered = fragment.lower()
    return SYLLABLE_ALIASES.get(lowered, lowered)


def is_valid_syllable(fragment: str) -> bool:
    """Return True when ``fragment`` is a legal ASCII pinyin syllable.

    Matching is case-insensitive; the original casing is preserved by the
    engine for traceability.
    """
    lowered = fragment.lower()
    return lowered in SYLLABLES or lowered in SYLLABLE_ALIASES


def syllable_count() -> int:
    """Number of canonical syllables in the built-in table."""
    return len(SYLLABLES)
