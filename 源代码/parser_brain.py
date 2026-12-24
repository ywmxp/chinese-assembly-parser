from collections import namedtuple
from collections import defaultdict

import brain

LEX = "LEX"

DISINHIBIT = "DISINHIBIT"
INHIBIT = "INHIBIT"

AreaRule = namedtuple("AreaRule", ["action", "area", "index"])
FiberRule = namedtuple("FiberRule", ["action", "area1", "area2", "index"])


class ParserBrain(brain.Brain):
    def __init__(self, p, vocabulary, all_areas, initial_areas, readout_rules, root_area, seed=0):
        brain.Brain.__init__(self, p, seed=seed)
        # LEX 里第 i 个词占第 i*k 到 (i+1)*k-1 号神经元
        self.word_index = {word: i for i, word in enumerate(vocabulary)}
        self.all_areas = all_areas
        self.initial_areas = initial_areas
        self.readout_rules = readout_rules
        self.root_area = root_area

        self.fiber_states = defaultdict()
        self.area_states = defaultdict(set)
        self.activated_fibers = defaultdict(set)
        self.initialize_states()

    def initialize_states(self):
        for from_area in self.all_areas:
            self.fiber_states[from_area] = defaultdict(set)
            for to_area in self.all_areas:
                self.fiber_states[from_area][to_area].add(0)

        for area in self.all_areas:
            self.area_states[area].add(0)

        for area in self.initial_areas:
            self.area_states[area].discard(0)

    def applyFiberRule(self, rule):
        if rule.action == INHIBIT:
            self.fiber_states[rule.area1][rule.area2].add(rule.index)
            self.fiber_states[rule.area2][rule.area1].add(rule.index)
        elif rule.action == DISINHIBIT:
            self.fiber_states[rule.area1][rule.area2].discard(rule.index)
            self.fiber_states[rule.area2][rule.area1].discard(rule.index)

    def applyAreaRule(self, rule):
        if rule.action == INHIBIT:
            self.area_states[rule.area].add(rule.index)
        elif rule.action == DISINHIBIT:
            self.area_states[rule.area].discard(rule.index)

    def applyRule(self, rule):
        if isinstance(rule, FiberRule):
            self.applyFiberRule(rule)
        else:
            self.applyAreaRule(rule)

    def parse_project(self):
        project_map = self.getProjectMap()
        self.remember_fibers(project_map)
        self.project({}, project_map)

    # 记下所有投影过的纤维，读出的时候只走这些
    def remember_fibers(self, project_map):
        for from_area, to_areas in project_map.items():
            self.activated_fibers[from_area].update(to_areas)

    def getProjectMap(self):
        proj_map = defaultdict(set)
        for area1 in self.all_areas:
            if len(self.area_states[area1]) == 0:
                for area2 in self.all_areas:
                    if area1 == LEX and area2 == LEX:
                        continue
                    if len(self.area_states[area2]) == 0:
                        if len(self.fiber_states[area1][area2]) == 0:
                            if self.area_by_name[area1].winners:
                                proj_map[area1].add(area2)
                            if self.area_by_name[area2].winners:
                                proj_map[area2].add(area2)
        return proj_map

    def activateWord(self, area_name, word):
        area = self.area_by_name[area_name]
        k = area.k
        assembly_start = self.word_index[word] * k
        area.winners = list(range(assembly_start, assembly_start + k))
        area.fix_assembly()

    def getWord(self, area_name, min_overlap=0.7):
        winners = set(self.area_by_name[area_name].winners)
        area_k = self.area_by_name[area_name].k
        threshold = min_overlap * area_k
        for word, index in self.word_index.items():
            word_assembly = set(range(index * area_k, (index + 1) * area_k))
            if len(winners & word_assembly) >= threshold:
                return word
        return "<NON-WORD>"

    def getActivatedFibers(self):
        # 按读出规则里的顺序筛选，这样每次输出的顺序都一样
        pruned_activated_fibers = {}
        for from_area, to_areas in self.readout_rules.items():
            pruned_activated_fibers[from_area] = [
                to_area for to_area in to_areas if to_area in self.activated_fibers[from_area]
            ]
        return pruned_activated_fibers

    def parse(self, words, actions, project_rounds=20):
        for word, action in zip(words, actions):
            self.activateWord(LEX, word)
            for rule in action["PRE_RULES"]:
                self.applyRule(rule)

            # LEX 投进去的脑区先清空，其他脑区固定不动
            proj_map = self.getProjectMap()
            lex_targets = proj_map.get(LEX, set())
            for area in proj_map:
                if area == LEX:
                    continue
                if area in lex_targets:
                    self.area_by_name[area].unfix_assembly()
                    self.area_by_name[area].winners = []
                else:
                    self.area_by_name[area].fix_assembly()

            for _ in range(project_rounds):
                self.parse_project()

            for rule in action["POST_RULES"]:
                self.applyRule(rule)

        return self.readOut()

    def readOut(self):
        self.disable_plasticity = True
        for area in self.all_areas:
            self.area_by_name[area].unfix_assembly()

        activated_fibers = self.getActivatedFibers()
        dependencies = []

        def read_out(area):
            to_areas = activated_fibers[area]
            self.project({}, {area: to_areas})
            this_word = self.getWord(LEX)

            for to_area in to_areas:
                if to_area == LEX:
                    continue
                self.project({}, {to_area: [LEX]})
                other_word = self.getWord(LEX)
                dependencies.append((this_word, other_word, to_area))

            for to_area in to_areas:
                if to_area != LEX:
                    read_out(to_area)

        read_out(self.root_area)
        return dependencies
