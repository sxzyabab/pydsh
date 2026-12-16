'本地注册表的事件路由：订阅按过滤归档，每次提交向每个匹配监听器投递一次并包含错误'
from dataclasses import dataclass as 数据类
from ...内核.作用域 import 匿名条目,获取作用域

@数据类
class 订阅:
    '一次监听：过滤条件和回调'
    过滤:dict
    监听器:object

class 任务层:
    '控制器与 {owners:scope} 订阅所在的作用域层'
    def __init__(自身,_作用域=None):
        '建空层'
        自身.控制器=匿名条目()
        自身.作用域订阅=匿名条目()

    def __bool__(自身):
        '两张表任一有内容，这层就不是空层'
        return bool(自身.控制器) or bool(自身.作用域订阅)

class 任务事件枢纽:
    '{owners:scope} 记在登记层，其余过滤不看层'
    def __init__(自身,层集,警告):
        '记下层集与监听失败汇'
        自身.层集=层集
        自身.警告=警告
        自身.无作用域=[]

    def 订阅(自身,上下文,过滤,监听器):
        '把一次监听登记为 ctx 的副作用'
        订阅项=订阅(过滤,监听器)
        if ('owners' in 过滤) and 过滤['owners']=='scope':
            def 追加(作用域层):
                '记入本层作用域订阅'
                return 作用域层.作用域订阅.追加(订阅项)
            return 自身.层集.副作用(上下文,追加,{'标签':'jobs.events.subscribe()'})
        def 执行体():
            '登记无作用域订阅'
            自身.无作用域.append(订阅项)
            def 拆除():
                '注销'
                if 订阅项 in 自身.无作用域:
                    自身.无作用域.remove(订阅项)
            return 拆除
        return 上下文.副作用(执行体,'jobs.events.subscribe()')

    def 发出(自身,事件,所有者):
        '向每个匹配订阅投递一次事件，包含监听失败'
        所有者标识=None if 所有者 is None else 所有者.id
        for 订阅项 in list(自身.无作用域):
            过滤=订阅项.过滤
            if ('owner' in 过滤) and 所有者标识 is not None and 所有者标识!=过滤['owner']:
                continue
            自身.投递(订阅项,事件)
        for 订阅项 in 自身.层集.全局.作用域订阅:
            自身.投递(订阅项,事件)
        作用域=None if 所有者 is None else 获取作用域(所有者.ctx)
        for 作用域层 in 自身.层集.链上层(作用域):
            for 订阅项 in 作用域层.作用域订阅:
                自身.投递(订阅项,事件)

    def 投递(自身,订阅项,事件):
        '包含一次回调'
        try:
            订阅项.监听器(事件)
        except BaseException as 错误:
            自身.警告('jobs：事件监听器在 '+str(事件['type'])+' 上抛出：'+str(错误))

__all__=['订阅','任务层','任务事件枢纽']
