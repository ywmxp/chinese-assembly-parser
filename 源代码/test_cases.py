"""全部测试用例：句式编号、句子和手写的期望依赖 (头词, 依存词, 标签)，标签为依存词所在的脑区。"""
from collections import namedtuple
import itertools

TestCase = namedtuple("TestCase", ["pattern", "sentence", "expected"])

TEST_CASES = [
    # 句式 1：主语 +（副词）+ 不及物动词
    TestCase("句式 1", "我无可奈何地哭了", [("哭", "我", "SUBJ"), ("哭", "无可奈何", "ADVERB")]),
    TestCase("句式 1", "我哭了", [("哭", "我", "SUBJ")]),
    TestCase("句式 1", "可爱的小猫开心地笑了",
             [("笑", "小猫", "SUBJ"), ("笑", "开心", "ADVERB"), ("小猫", "可爱", "ADJ")]),

    # 句式 2：主语 + 表语/及物动词 + 宾语
    TestCase("句式 2", "我并非人类", [("并非", "我", "SUBJ"), ("并非", "人类", "OBJ")]),
    TestCase("句式 2", "我踢球", [("踢", "我", "SUBJ"), ("踢", "球", "OBJ")]),
    TestCase("句式 2", "他是老师", [("是", "他", "SUBJ"), ("是", "老师", "OBJ")]),
    TestCase("句式 2", "我看书", [("看", "我", "SUBJ"), ("看", "书", "OBJ")]),
    TestCase("句式 2", "我踢了球", [("踢", "我", "SUBJ"), ("踢", "球", "OBJ")]),

    # 句式 3：主语 + 表语 + 形容词
    TestCase("句式 3", "你真善良", [("真", "你", "SUBJ"), ("真", "善良", "ADJ")]),

    # 句式 4：形容词 + 主语 + 表语/及物动词 + 宾语
    TestCase("句式 4", "愚蠢的我并非人类",
             [("并非", "我", "SUBJ"), ("并非", "人类", "OBJ"), ("我", "愚蠢", "ADJ")]),
    TestCase("句式 4", "愚蠢的我踢球", [("踢", "我", "SUBJ"), ("踢", "球", "OBJ"), ("我", "愚蠢", "ADJ")]),

    # 句式 5：主语 + 表语/及物动词 + 形容词 + 宾语
    TestCase("句式 5", "我并非愚蠢的人类",
             [("并非", "我", "SUBJ"), ("并非", "人类", "OBJ"), ("人类", "愚蠢", "ADJ")]),
    TestCase("句式 5", "我踢硬邦邦的球", [("踢", "我", "SUBJ"), ("踢", "球", "OBJ"), ("球", "硬邦邦", "ADJ")]),

    # 句式 6：形容词 + 主语 + 表语/及物动词 + 形容词 + 宾语
    TestCase("句式 6", "聪明的我并非愚蠢的人类",
             [("并非", "我", "SUBJ"), ("并非", "人类", "OBJ"), ("我", "聪明", "ADJ"), ("人类", "愚蠢", "ADJ")]),
    TestCase("句式 6", "愚蠢的我踢硬邦邦的球",
             [("踢", "我", "SUBJ"), ("踢", "球", "OBJ"), ("我", "愚蠢", "ADJ"), ("球", "硬邦邦", "ADJ")]),
]

# 句式 7：（形容词）+ 主语 +（副词）+ 及物动词 +（量词）+（形容词）+ 宾语，4 个可选成分的全部 16 种组合
for has_subj_adj, has_adverb, has_quant, has_obj_adj in itertools.product([False, True], repeat=4):
    sentence = (
        ("愚蠢的" if has_subj_adj else "")
        + "我"
        + ("愤怒地" if has_adverb else "")
        + "踢"
        + ("一颗" if has_quant else "")
        + ("硬邦邦的" if has_obj_adj else "")
        + "球"
    )
    expected = [("踢", "我", "SUBJ"), ("踢", "球", "OBJ")]
    if has_subj_adj:
        expected.append(("我", "愚蠢", "ADJ"))
    if has_adverb:
        expected.append(("踢", "愤怒", "ADVERB"))
    if has_quant:
        expected.append(("球", "一颗", "QUANT"))
    if has_obj_adj:
        expected.append(("球", "硬邦邦", "ADJ"))
    TEST_CASES.append(TestCase("句式 7", sentence, expected))

TEST_CASES += [
    TestCase("句式 7", "勇敢的狗追一只猫",
             [("追", "狗", "SUBJ"), ("追", "猫", "OBJ"), ("狗", "勇敢", "ADJ"), ("猫", "一只", "QUANT")]),

    # 加分项：主语 + 表语 + 连续多个形容词，第 i 个形容词在第 i 个槽位脑区
    TestCase("加分项", "你真温柔善良大度",
             [("真", "你", "SUBJ"), ("真", "温柔", "ADJ"), ("真", "善良", "ADJ2"), ("真", "大度", "ADJ3")]),
    TestCase("加分项", "你真温柔善良大度可爱",
             [("真", "你", "SUBJ"), ("真", "温柔", "ADJ"), ("真", "善良", "ADJ2"), ("真", "大度", "ADJ3"),
              ("真", "可爱", "ADJ4")]),

    # 其他组合：定语形容词与表语形容词同在一句；量词修饰主语
    TestCase("其他", "聪明的我真善良", [("真", "我", "SUBJ"), ("真", "善良", "ADJ"), ("我", "聪明", "ADJ")]),
    TestCase("其他", "一只猫追狗", [("追", "猫", "SUBJ"), ("追", "狗", "OBJ"), ("猫", "一只", "QUANT")]),
]
