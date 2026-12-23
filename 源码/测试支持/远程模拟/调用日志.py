from __future__ import annotations

class 调用记录:
    '一次一元调用：规则被选中时记入，规则结算时落定'

    def __init__(自身,端点:str,参数:object,状态:str,结果:object,序号:int):
        '记下端点、参数、状态、结果与序号'
        自身.端点=端点
        自身.参数=参数
        自身.状态=状态#pending/answered/failed
        自身.结果=结果
        自身.序号=序号

class 流记录:
    '一次流打开及其当前状态'

    def __init__(自身,端点:str,参数:object,状态:str,已推数:int,序号:int):
        '记下端点、参数、状态、已推数与序号'
        自身.端点=端点
        自身.参数=参数
        自身.状态=状态#open/ended/failed/cancelled
        自身.已推数=已推数
        自身.序号=序号

class 漏配记录:
    '一次没有找到规则的请求'

    def __init__(自身,端点:str,模式:str):
        '记下端点与请求模式'
        自身.端点=端点
        自身.模式=模式#unary或stream

class 调用日志库:
    'mock 的日志库'

    def __init__(自身):
        '空日志'
        自身._调用条目=[]
        自身._流条目=[]
        自身._漏配条目=[]
        自身._序号=0

    def 调用列表(自身,端点:str|None=None)->list:
        '一元调用，最旧在前，带实时状态'
        return [条目 for 条目 in 自身._调用条目 if 端点 is None or 条目.端点==端点]

    def 流列表(自身,端点:str|None=None)->list:
        '流打开，最旧在前，带实时状态'
        return [条目 for 条目 in 自身._流条目 if 端点 is None or 条目.端点==端点]

    def 请求列表(自身,端点:str|None=None)->list:
        '每次一元调用与流打开的第一个位置参数，最旧在前'
        条目表=list(自身.调用列表(端点))+list(自身.流列表(端点))
        结果=[]
        for 条目 in 条目表:
            if 端点 is not None or not 条目.端点.startswith('$'):#无端点时去掉$前缀
                结果.append(条目)
        def 取序号(条目:调用记录|流记录)->int:
            '排序键'
            return 条目.序号
        结果.sort(key=取序号)
        首参表=[]
        for 条目 in 结果:
            首参表.append(条目.参数[0] if len(条目.参数)>0 else None)
        return 首参表

    def 漏配列表(自身)->list:
        '没有找到规则的请求，最旧在前'
        return list(自身._漏配条目)

    def 记调用(自身,端点:str,参数:object)->调用记录:
        '记录一次已选中规则的调用，返回可变条目'
        自身._序号+=1
        记录=调用记录(端点,参数,'pending',None,自身._序号)
        自身._调用条目.append(记录)
        return 记录

    def 记流(自身,端点:str,参数:object)->流记录:
        '记录一次流打开，返回可变条目'
        自身._序号+=1
        记录=流记录(端点,参数,'open',0,自身._序号)
        自身._流条目.append(记录)
        return 记录

    def 记漏配(自身,端点:str,模式:str):
        '记录一次没有规则的请求'
        自身._漏配条目.append(漏配记录(端点,模式))
