"""中文语法描述：脑区、词汇表、词性规则（动作）、读出规则，以及分词与动作选择。"""
import logging

import jieba

from parser_brain import LEX, INHIBIT, DISINHIBIT, AreaRule, FiberRule, Action, Language, ParserBrain

SUBJ, OBJ, VERB, ADVERB, QUANT = "SUBJ", "OBJ", "VERB", "ADVERB", "QUANT"
ADJ, ADJ2, ADJ3, ADJ4 = "ADJ", "ADJ2", "ADJ3", "ADJ4"
# 连续的表语形容词依次放进这些脑区（论文第 6 节 COMP1..COMPm 的做法）
PREDICATIVE_ADJ_AREAS = [ADJ, ADJ2, ADJ3, ADJ4]

NOUN = "名词"          # 含代词
TRANS_VERB = "及物动词"
INTRANS_VERB = "不及物动词"
COPULA = "系词"        # 课件中的“表语”：并非 / 是 / 真
ADJECTIVE = "形容词"
QUANTIFIER = "数量词"
PARTICLE = "助词"      # 的 / 地 / 了

LEXICON = {
    "我": NOUN, "你": NOUN, "他": NOUN, "人类": NOUN, "球": NOUN, "书": NOUN,
    "小猫": NOUN, "鱼": NOUN, "老师": NOUN, "狗": NOUN, "猫": NOUN,
    "踢": TRANS_VERB, "看": TRANS_VERB, "吃": TRANS_VERB, "追": TRANS_VERB, "喜欢": TRANS_VERB,
    "笑": INTRANS_VERB, "哭": INTRANS_VERB,
    "并非": COPULA, "是": COPULA, "真": COPULA,
    "愚蠢": ADJECTIVE, "聪明": ADJECTIVE, "善良": ADJECTIVE, "温柔": ADJECTIVE,
    "大度": ADJECTIVE, "硬邦邦": ADJECTIVE, "愤怒": ADJECTIVE, "无可奈何": ADJECTIVE,
    "可爱": ADJECTIVE, "开心": ADJECTIVE, "勇敢": ADJECTIVE,
    "一颗": QUANTIFIER, "一只": QUANTIFIER, "一本": QUANTIFIER,
    "的": PARTICLE, "地": PARTICLE, "了": PARTICLE,
}

NOUN_ACTION = Action(
    pre_rules=[
        FiberRule(DISINHIBIT, LEX, SUBJ, 0),
        FiberRule(DISINHIBIT, LEX, OBJ, 0),
        FiberRule(DISINHIBIT, ADJ, SUBJ, 0),
        FiberRule(DISINHIBIT, ADJ, OBJ, 0),
        FiberRule(DISINHIBIT, QUANT, SUBJ, 0),
        FiberRule(DISINHIBIT, QUANT, OBJ, 0),
        FiberRule(DISINHIBIT, VERB, OBJ, 0),
    ],
    post_rules=[
        # 修饰语用完即关，否则修饰主语的形容词会在宾语出现时再次投影进 OBJ
        AreaRule(INHIBIT, ADJ, 0),
        AreaRule(INHIBIT, QUANT, 0),
        FiberRule(INHIBIT, LEX, SUBJ, 0),
        FiberRule(INHIBIT, LEX, OBJ, 0),
        FiberRule(INHIBIT, ADJ, SUBJ, 0),
        FiberRule(INHIBIT, ADJ, OBJ, 0),
        FiberRule(INHIBIT, QUANT, SUBJ, 0),
        FiberRule(INHIBIT, QUANT, OBJ, 0),
        FiberRule(INHIBIT, VERB, OBJ, 0),
    ],
)

VERB_PRE_RULES = [
    FiberRule(DISINHIBIT, LEX, VERB, 0),
    FiberRule(DISINHIBIT, VERB, SUBJ, 0),
    FiberRule(DISINHIBIT, VERB, ADVERB, 0),
    # 只去掉 1 号因子：前面出现过状语时 ADVERB 才会因此打开
    AreaRule(DISINHIBIT, ADVERB, 1),
]

TRANS_VERB_ACTION = Action(
    pre_rules=VERB_PRE_RULES,
    post_rules=[
        FiberRule(INHIBIT, LEX, VERB, 0),
        AreaRule(DISINHIBIT, OBJ, 0),
        AreaRule(INHIBIT, SUBJ, 0),
        AreaRule(INHIBIT, ADVERB, 0),
    ],
)

INTRANS_VERB_ACTION = Action(
    pre_rules=VERB_PRE_RULES,
    post_rules=[
        FiberRule(INHIBIT, LEX, VERB, 0),
        AreaRule(INHIBIT, SUBJ, 0),
        AreaRule(INHIBIT, ADVERB, 0),
    ],
)

# 不像英文系词那样预先打开 ADJ–VERB，否则“我并非愚蠢的人类”中的“愚蠢”会连到“并非”上
COPULA_ACTION = Action(
    pre_rules=[
        FiberRule(DISINHIBIT, LEX, VERB, 0),
        FiberRule(DISINHIBIT, VERB, SUBJ, 0),
    ],
    post_rules=[
        FiberRule(INHIBIT, LEX, VERB, 0),
        AreaRule(DISINHIBIT, OBJ, 0),
        AreaRule(INHIBIT, SUBJ, 0),
    ],
)

ATTRIBUTIVE_ADJ_ACTION = Action(
    pre_rules=[AreaRule(DISINHIBIT, ADJ, 0), FiberRule(DISINHIBIT, LEX, ADJ, 0)],
    post_rules=[FiberRule(INHIBIT, LEX, ADJ, 0)],
)

ADVERBIAL_ACTION = Action(
    pre_rules=[AreaRule(DISINHIBIT, ADVERB, 0), FiberRule(DISINHIBIT, LEX, ADVERB, 0)],
    # 用 1 号因子暂时关闭 ADVERB，等动词的 pre 规则再打开
    post_rules=[FiberRule(INHIBIT, LEX, ADVERB, 0), AreaRule(INHIBIT, ADVERB, 1)],
)

QUANTIFIER_ACTION = Action(
    pre_rules=[AreaRule(DISINHIBIT, QUANT, 0), FiberRule(DISINHIBIT, LEX, QUANT, 0)],
    post_rules=[FiberRule(INHIBIT, LEX, QUANT, 0)],
)

# 助词只用于选择前一个形容词的动作，本身不打开任何纤维
PARTICLE_ACTION = Action(pre_rules=[], post_rules=[])


def predicative_adjective_action(area):
    return Action(
        pre_rules=[
            AreaRule(DISINHIBIT, area, 0),
            FiberRule(DISINHIBIT, LEX, area, 0),
            FiberRule(DISINHIBIT, VERB, area, 0),
        ],
        post_rules=[
            FiberRule(INHIBIT, LEX, area, 0),
            FiberRule(INHIBIT, VERB, area, 0),
        ],
    )


CATEGORY_ACTIONS = {
    NOUN: NOUN_ACTION,
    TRANS_VERB: TRANS_VERB_ACTION,
    INTRANS_VERB: INTRANS_VERB_ACTION,
    COPULA: COPULA_ACTION,
    QUANTIFIER: QUANTIFIER_ACTION,
    PARTICLE: PARTICLE_ACTION,
}

CHINESE = Language(
    areas=[SUBJ, OBJ, VERB, ADJ, ADJ2, ADJ3, ADJ4, ADVERB, QUANT],
    initial_areas=[LEX, SUBJ, VERB],
    vocabulary=list(LEXICON),
    readout_rules={
        VERB: [SUBJ, OBJ, ADVERB, ADJ, ADJ2, ADJ3, ADJ4],
        SUBJ: [QUANT, ADJ],
        OBJ: [QUANT, ADJ],
    },
    root_area=VERB,
)

# 词汇表里的词给很高的词频，让 jieba 优先切出它们（例如把“踢球”切成“踢 / 球”）
LEXICON_WORD_FREQ = 1_000_000

jieba.setLogLevel(logging.WARNING)
_tokenizer = jieba.Tokenizer()
for _word in LEXICON:
    _tokenizer.add_word(_word, freq=LEXICON_WORD_FREQ)


def segment(sentence):
    words = _tokenizer.lcut(sentence, HMM=False)
    unknown_words = [word for word in words if word not in LEXICON]
    if unknown_words:
        raise ValueError(f"词汇表中没有这些词：{unknown_words}")
    return words


def choose_actions(words):
    """形容词的动作由紧跟其后的助词决定；连续的表语形容词按出现顺序放进不同脑区。"""
    actions = []
    predicative_count = 0
    for position, word in enumerate(words):
        category = LEXICON[word]
        if category != ADJECTIVE:
            actions.append(CATEGORY_ACTIONS[category])
            continue

        next_word = words[position + 1] if position + 1 < len(words) else None
        if next_word == "的":
            actions.append(ATTRIBUTIVE_ADJ_ACTION)
        elif next_word == "地":
            actions.append(ADVERBIAL_ACTION)
        else:
            # 抑制/去抑制是幂等的集合操作，无法区分第几个表语形容词，只能在这里按顺序分配脑区
            if predicative_count == len(PREDICATIVE_ADJ_AREAS):
                raise ValueError(f"最多支持 {len(PREDICATIVE_ADJ_AREAS)} 个连续的表语形容词")
            actions.append(predicative_adjective_action(PREDICATIVE_ADJ_AREAS[predicative_count]))
            predicative_count += 1
    return actions


def parse(sentence, seed=0):
    """每句话新建一个 ParserBrain，避免上一句留下的连接影响本句。"""
    words = segment(sentence)
    brain = ParserBrain(CHINESE, seed=seed)
    return words, brain.parse(words, choose_actions(words))
