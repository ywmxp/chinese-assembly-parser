from chinese_parser import parse
from test_cases import TEST_CASES


def main():
    passed = 0
    for i, (pattern, sentence, expected) in enumerate(TEST_CASES, 1):
        words, dependencies = parse(sentence)
        # 排序后再比，不管依赖输出的先后顺序
        ok = sorted(dependencies) == sorted(expected)
        if ok:
            passed += 1

        print(f"[{i}] {pattern}  {sentence}")
        print("    分词：" + " / ".join(words))
        for head, dependent, label in dependencies:
            print(f"    ({head}, {dependent}, {label})")
        print("    结果：" + ("正确" if ok else f"错误，期望 {expected}"))

    print(f"共 {len(TEST_CASES)} 个测试用例，正确 {passed} 个")


if __name__ == "__main__":
    main()
