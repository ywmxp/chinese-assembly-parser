import logging
from collections import defaultdict

import jieba

from parser_brain import ParserBrain, AreaRule, FiberRule, LEX, DISINHIBIT, INHIBIT

SUBJ = "SUBJ"
OBJ = "OBJ"
VERB = "VERB"
ADJ = "ADJ"
ADJ2 = "ADJ2"
ADJ3 = "ADJ3"
ADJ4 = "ADJ4"
ADVERB = "ADVERB"
QUANT = "QUANT"

AREAS = [LEX, SUBJ, OBJ, VERB, ADJ, ADJ2, ADJ3, ADJ4, ADVERB, QUANT]
RECURRENT_AREAS = [SUBJ, OBJ, VERB, ADJ, ADJ2, ADJ3, ADJ4, ADVERB, QUANT]

# 连着出现的表语形容词依次放进这几个脑区
PRED_ADJ_AREAS = [ADJ, ADJ2, ADJ3, ADJ4]

CHINESE_READOUT_RULES = {
    VERB: [LEX, SUBJ, OBJ, ADVERB, ADJ, ADJ2, ADJ3, ADJ4],
    SUBJ: [LEX, QUANT, ADJ],
    OBJ: [LEX, QUANT, ADJ],
    ADJ: [LEX],
    ADJ2: [LEX],
    ADJ3: [LEX],
    ADJ4: [LEX],
    ADVERB: [LEX],
    QUANT: [LEX],
}

NOUN = "noun"
TRANS_VERB = "trans_verb"
INTRANS_VERB = "intrans_verb"
COPULA = "copula"
ADJECTIVE = "adjective"
QUANTIFIER = "quantifier"
PARTICLE = "particle"

LEXEME_DICT = {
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


def generic_noun():
    return {
        "PRE_RULES": [
            FiberRule(DISINHIBIT, LEX, SUBJ, 0),
            FiberRule(DISINHIBIT, LEX, OBJ, 0),
            FiberRule(DISINHIBIT, ADJ, SUBJ, 0),
            FiberRule(DISINHIBIT, ADJ, OBJ, 0),
            FiberRule(DISINHIBIT, QUANT, SUBJ, 0),
            FiberRule(DISINHIBIT, QUANT, OBJ, 0),
            FiberRule(DISINHIBIT, VERB, OBJ, 0),
        ],
        "POST_RULES": [
            # ADJ 不关的话，主语前的形容词会在宾语出现时再连到宾语上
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
    }


def generic_trans_verb():
    return {
        "PRE_RULES": [
            FiberRule(DISINHIBIT, LEX, VERB, 0),
            FiberRule(DISINHIBIT, VERB, SUBJ, 0),
            FiberRule(DISINHIBIT, VERB, ADVERB, 0),
            # 只去掉1号，前面有状语时 ADVERB 才会打开
            AreaRule(DISINHIBIT, ADVERB, 1),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, VERB, 0),
            AreaRule(DISINHIBIT, OBJ, 0),
            AreaRule(INHIBIT, SUBJ, 0),
            AreaRule(INHIBIT, ADVERB, 0),
        ],
    }


def generic_intrans_verb():
    return {
        "PRE_RULES": [
            FiberRule(DISINHIBIT, LEX, VERB, 0),
            FiberRule(DISINHIBIT, VERB, SUBJ, 0),
            FiberRule(DISINHIBIT, VERB, ADVERB, 0),
            AreaRule(DISINHIBIT, ADVERB, 1),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, VERB, 0),
            AreaRule(INHIBIT, SUBJ, 0),
            AreaRule(INHIBIT, ADVERB, 0),
        ],
    }


# 不打开 ADJ-VERB，否则宾语前的定语形容词也会连到系词上
def generic_copula():
    return {
        "PRE_RULES": [
            FiberRule(DISINHIBIT, LEX, VERB, 0),
            FiberRule(DISINHIBIT, VERB, SUBJ, 0),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, VERB, 0),
            AreaRule(DISINHIBIT, OBJ, 0),
            AreaRule(INHIBIT, SUBJ, 0),
        ],
    }


# 定语形容词，后面跟 的
def generic_adjective():
    return {
        "PRE_RULES": [
            AreaRule(DISINHIBIT, ADJ, 0),
            FiberRule(DISINHIBIT, LEX, ADJ, 0),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, ADJ, 0),
        ],
    }


# 状语，后面跟 地
def generic_adverb():
    return {
        "PRE_RULES": [
            AreaRule(DISINHIBIT, ADVERB, 0),
            FiberRule(DISINHIBIT, LEX, ADVERB, 0),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, ADVERB, 0),
            # 先用1号关上，等动词来了再打开
            AreaRule(INHIBIT, ADVERB, 1),
        ],
    }


# 表语形容词，area 是它放进去的脑区
def generic_pred_adjective(area):
    return {
        "PRE_RULES": [
            AreaRule(DISINHIBIT, area, 0),
            FiberRule(DISINHIBIT, LEX, area, 0),
            FiberRule(DISINHIBIT, VERB, area, 0),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, area, 0),
            FiberRule(INHIBIT, VERB, area, 0),
        ],
    }


# 数量词
def generic_quantifier():
    return {
        "PRE_RULES": [
            AreaRule(DISINHIBIT, QUANT, 0),
            FiberRule(DISINHIBIT, LEX, QUANT, 0),
        ],
        "POST_RULES": [
            FiberRule(INHIBIT, LEX, QUANT, 0),
        ],
    }


# 的 地 了 只用来判断前一个形容词怎么用，本身什么都不做
def generic_particle():
    return {
        "PRE_RULES": [],
        "POST_RULES": [],
    }


POS_RULES = {
    NOUN: generic_noun,
    TRANS_VERB: generic_trans_verb,
    INTRANS_VERB: generic_intrans_verb,
    COPULA: generic_copula,
    QUANTIFIER: generic_quantifier,
    PARTICLE: generic_particle,
}


class ChineseParserBrain(ParserBrain):
    def __init__(self, p=0.1, non_LEX_n=10000, non_LEX_k=100, LEX_k=20,
                 default_beta=0.2, LEX_beta=1.0, recurrent_beta=0.05, interarea_beta=0.5, seed=0):
        ParserBrain.__init__(self, p,
                             vocabulary=list(LEXEME_DICT),
                             all_areas=AREAS,
                             initial_areas=[LEX, SUBJ, VERB],
                             readout_rules=CHINESE_READOUT_RULES,
                             root_area=VERB,
                             seed=seed)

        self.add_explicit_area(LEX, len(LEXEME_DICT) * LEX_k, LEX_k, default_beta)
        for area in RECURRENT_AREAS:
            self.add_area(area, non_LEX_n, non_LEX_k, default_beta)

        custom_plasticities = defaultdict(list)
        for area in RECURRENT_AREAS:
            custom_plasticities[LEX].append((area, LEX_beta))
            custom_plasticities[area].append((LEX, LEX_beta))
            custom_plasticities[area].append((area, recurrent_beta))
            for other_area in RECURRENT_AREAS:
                if other_area == area:
                    continue
                custom_plasticities[area].append((other_area, interarea_beta))

        self.update_plasticities(area_update_map=custom_plasticities)


jieba.setLogLevel(logging.WARNING)
tokenizer = jieba.Tokenizer()
# 词频给高一点，让 jieba 优先切出词汇表里的词
for word in LEXEME_DICT:
    tokenizer.add_word(word, freq=1000000)


def segment(sentence):
    words = tokenizer.lcut(sentence, HMM=False)
    unknown = [w for w in words if w not in LEXEME_DICT]
    if unknown:
        raise ValueError("词汇表里没有这些词: " + " ".join(unknown))
    return words


# 形容词看后面一个词：的 -> 定语，地 -> 状语，都不是就当表语
def choose_actions(words):
    actions = []
    pred_adj_count = 0
    for i, word in enumerate(words):
        pos = LEXEME_DICT[word]
        if pos != ADJECTIVE:
            actions.append(POS_RULES[pos]())
            continue

        next_word = words[i + 1] if i + 1 < len(words) else None
        if next_word == "的":
            actions.append(generic_adjective())
        elif next_word == "地":
            actions.append(generic_adverb())
        else:
            # 规则没法区分这是第几个表语形容词，只能在这里数
            if pred_adj_count == len(PRED_ADJ_AREAS):
                raise ValueError("表语形容词最多 %d 个" % len(PRED_ADJ_AREAS))
            actions.append(generic_pred_adjective(PRED_ADJ_AREAS[pred_adj_count]))
            pred_adj_count += 1
    return actions


def parse(sentence, seed=0):
    words = segment(sentence)
    # 每句话都要新建一个，不然上一句建立的连接还在
    b = ChineseParserBrain(seed=seed)
    return words, b.parse(words, choose_actions(words))
