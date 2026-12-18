"""与具体语言无关的集合演算依赖解析器（论文第 4 节的 Parser、第 6 节的 UParser）。

一门语言由 Language 描述：除 LEX 外的脑区、初始去抑制的脑区、词汇表、读出规则和根脑区；
每个词的动作 α_w 由语言前端按上下文选好后传入 ParserBrain.parse。
本模块由 dmitropolsky/assemblies 中的 parser.py 整理而来，解析与读出的执行过程与原实现一致。
"""
from collections import defaultdict, namedtuple

import brain

LEX = "LEX"

INHIBIT = "INHIBIT"
DISINHIBIT = "DISINHIBIT"

AreaRule = namedtuple("AreaRule", ["action", "area", "index"])
FiberRule = namedtuple("FiberRule", ["action", "area1", "area2", "index"])
# 词的动作 α_w：pre_rules 在 project* 之前执行，post_rules 在 project* 之后执行
Action = namedtuple("Action", ["pre_rules", "post_rules"])
Language = namedtuple("Language", ["areas", "initial_areas", "vocabulary", "readout_rules", "root_area"])
Dependency = namedtuple("Dependency", ["head", "dependent", "label"])

# 模型超参数，取原 parser.py 中 EnglishParserBrain 的默认值
P = 0.1
NON_LEX_N = 10000
NON_LEX_K = 100
LEX_K = 20
DEFAULT_BETA = 0.2
LEX_BETA = 1.0
RECURRENT_BETA = 0.05
INTERAREA_BETA = 0.5
PROJECT_ROUNDS = 20
# getWord() 判定 LEX 中的神经集对应某个词所需的最低重合比例
MIN_OVERLAP = 0.7

NON_WORD = "<NON-WORD>"


class ParserBrain(brain.Brain):
    def __init__(self, language, seed=0):
        super().__init__(P, seed=seed)
        self.language = language
        self.word_index = {word: index for index, word in enumerate(language.vocabulary)}

        # LEX 为每个词预设互不相交的 k 个神经元：第 i 个词占用 [i*k, (i+1)*k)
        self.add_explicit_area(LEX, len(language.vocabulary) * LEX_K, LEX_K, DEFAULT_BETA)
        for area in language.areas:
            self.add_area(area, NON_LEX_N, NON_LEX_K, DEFAULT_BETA)
        self._set_plasticities()

        # 脑区与纤维当前的抑制因子集合，集合为空即处于去抑制状态；初始时全部被 0 号抑制因子抑制
        self.area_inhibitors = {area: {0} for area in [LEX, *language.areas]}
        for area in language.initial_areas:
            self.area_inhibitors[area].clear()
        self.fiber_inhibitors = defaultdict(lambda: {0})
        # 解析过程中发生过的投影 from_area -> {to_area}，读出时只沿这些纤维进行
        self.fired_fibers = defaultdict(set)

    def _set_plasticities(self):
        plasticities = defaultdict(list)
        for area in self.language.areas:
            plasticities[LEX].append((area, LEX_BETA))
            plasticities[area].append((LEX, LEX_BETA))
            plasticities[area].append((area, RECURRENT_BETA))
            for other_area in self.language.areas:
                if other_area != area:
                    plasticities[area].append((other_area, INTERAREA_BETA))
        self.update_plasticities(area_update_map=plasticities)

    def parse(self, words, actions):
        """论文算法 2：逐词激活 LEX 中的神经集，依次执行该词动作的 pre 规则、project*、post 规则，最后读出依赖。"""
        for word, action in zip(words, actions):
            self._activate_word(word)
            for rule in action.pre_rules:
                self._apply_rule(rule)
            self._strong_project()
            for rule in action.post_rules:
                self._apply_rule(rule)
        return self._read_out()

    def _activate_word(self, word):
        lex = self.area_by_name[LEX]
        assembly_start = self.word_index[word] * lex.k
        lex.winners = list(range(assembly_start, assembly_start + lex.k))
        lex.fix_assembly()

    def _apply_rule(self, rule):
        if isinstance(rule, AreaRule):
            inhibitors = self.area_inhibitors[rule.area]
        else:
            inhibitors = self.fiber_inhibitors[frozenset((rule.area1, rule.area2))]

        if rule.action == INHIBIT:
            inhibitors.add(rule.index)
        else:
            inhibitors.discard(rule.index)

    def _project_map(self):
        """当前去抑制脑区之间沿去抑制纤维的投影：有神经集的一端投向另一端，接收投影的脑区同时自投影。"""
        open_areas = [area for area, inhibitors in self.area_inhibitors.items() if not inhibitors]
        project_map = defaultdict(set)
        for area1 in open_areas:
            for area2 in open_areas:
                if area1 == area2 or self.fiber_inhibitors[frozenset((area1, area2))]:
                    continue
                if self.area_by_name[area1].winners:
                    project_map[area1].add(area2)
                if self.area_by_name[area2].winners:
                    project_map[area2].add(area2)
        return project_map

    def _strong_project(self):
        """project*：在所有去抑制的脑区和纤维之间反复投影，直至各脑区的神经集稳定。"""
        project_map = self._project_map()
        lex_targets = project_map.get(LEX, set())
        for area in project_map:
            if area == LEX:
                continue
            if area in lex_targets:
                # LEX 要在该脑区为当前词形成新的神经集，先清除旧神经集
                self.area_by_name[area].unfix_assembly()
                self.area_by_name[area].winners = []
            else:
                # 其余已有神经集的脑区只作为输入，保持神经集不变，仅由赫布可塑性加强连接
                self.area_by_name[area].fix_assembly()

        for _ in range(PROJECT_ROUNDS):
            project_map = self._project_map()
            for from_area, to_areas in project_map.items():
                self.fired_fibers[from_area].update(to_areas)
            self.project({}, project_map)

    def _read_out(self):
        """论文算法 3：从根脑区（谓语）出发，沿解析时激活过的纤维深度优先读出全部依赖。"""
        self.disable_plasticity = True
        for area in self.area_by_name.values():
            area.unfix_assembly()
        dependencies = []
        self._read_out_area(self.language.root_area, dependencies)
        return dependencies

    def _read_out_area(self, area, dependencies):
        child_areas = [
            child_area
            for child_area in self.language.readout_rules.get(area, [])
            if child_area in self.fired_fibers[area]
        ]
        self.project({}, {area: [LEX, *child_areas]})
        head_word = self._get_word()
        for child_area in child_areas:
            self.project({}, {child_area: [LEX]})
            dependencies.append(Dependency(head_word, self._get_word(), child_area))
        for child_area in child_areas:
            self._read_out_area(child_area, dependencies)

    def _get_word(self):
        """getWord()：把 LEX 中当前的神经集翻译为与之重合度达到阈值的预设单词。"""
        lex = self.area_by_name[LEX]
        winners = set(lex.winners)
        for word, index in self.word_index.items():
            word_assembly = set(range(index * lex.k, (index + 1) * lex.k))
            if len(winners & word_assembly) >= MIN_OVERLAP * lex.k:
                return word
        return NON_WORD
