'四个仓：远程贡献、查找提供方、Context 提供方与资源种类'
from __future__ import annotations
lazy import json
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .注册表键 import (
    全局资源种类,查找保留,宿主保留,
    注册表键工具,
)
lazy from .描述符仓 import (
    变更源,注册表变更,远程注册视图,查找注册视图,上下文注册视图,资源注册视图,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .描述符仓 import 描述符仓

__all__=['远程仓','查找仓','上下文仓','资源仓']

class 远程仓:
    '按包名登记远程贡献'
    def __init__(自身,描述符仓实例:描述符仓):
        '持有描述符仓'
        自身.描述符仓=描述符仓实例
        自身.包表={}

    def 视图(自身,上下文:上下文)->远程注册视图:
        '组装远程注册表视图'
        def 登记贡献(贡献:dict)->object:
            return 自身.登记(上下文,贡献)

        def 订阅描述符(监听器:可调用)->object:
            return 自身.描述符仓.订阅(上下文,监听器)

        return 远程注册视图(登记贡献,自身.描述符仓.取,自身.描述符仓.列出,订阅描述符)

    def 登记(自身,上下文:上下文,贡献:dict)->object:
        '同包已登记则拒绝'
        注册表键工具.校验段('远程包名',贡献['package'])
        if 贡献['package'] in 自身.包表:
            注册表键工具.拒绝(f'类型化远程调用：远程包 "{贡献["package"]}" 已经登记')
        自身.描述符仓.校验(贡献['descriptors'])
        拥有者={}
        包表=自身.包表
        描述符仓=自身.描述符仓
        包名=贡献['package']
        描述符列表=贡献['descriptors']

        def 装上():
            包表[包名]=拥有者
            描述符仓.提交(拥有者,描述符列表)

        def 拆掉():
            注册表键工具.引用相同才删(包表,包名,拥有者)
            描述符仓.撤回(拥有者,描述符列表)

        标签='typert.remotes.register('+json.dumps(包名,ensure_ascii=False)+')'
        return 注册表键工具.挂寿命(上下文,标签,装上,拆掉)

class 查找仓:
    '查找提供方与覆盖解析器'
    def __init__(自身,报告:可调用):
        '创建变更源'
        自身.提供方表={}
        自身.解析器表={}
        自身.声明表={}
        自身.变更=变更源(报告)

    def 视图(自身,上下文:上下文)->查找注册视图:
        '组装查找面'
        def 登记提供方(键:str,提供方:dict)->object:
            return 自身.登记(上下文,键,提供方)

        def 配置解析器(键:str,解析器:可调用)->object:
            return 自身.配置(上下文,键,解析器)

        def 列出声明()->list:
            return list(自身.声明表.values())

        def 列出键()->list:
            return list(自身.提供方表.keys())

        def 订阅变更(监听器:可调用)->object:
            return 自身.变更.订阅(上下文,监听器)

        return 查找注册视图(登记提供方,配置解析器,自身.取,列出声明,列出键,订阅变更)

    def 取(自身,键:str)->dict|None:
        '无提供方则 None。有覆盖时保留 resource'
        条目=自身.提供方表.get(键)
        if 条目 is None:
            return None
        return 注册表键工具.套上覆盖(条目['provider'],自身.解析器表.get(键),查找保留)

    def 配置(自身,上下文:上下文,键:str,解析器:可调用)->object:
        '重复配置则拒绝'
        注册表键工具.校验段('查找键',键)
        if 键 in 自身.解析器表:
            注册表键工具.拒绝(f'类型化远程调用：查找 "{键}" 的解析器已经配置')
        拥有者={}

        def 解析标识(标识:object)->object:
            return 解析器(标识)

        条目={'provider':{'resolve':解析标识},'owner':拥有者}
        解析器表=自身.解析器表
        变更=自身.变更

        def 装上():
            解析器表[键]=条目
            变更.发出(注册表变更('lookup',键))

        def 拆掉():
            if 注册表键工具.引用相同才删(解析器表,键,条目):
                变更.发出(注册表变更('lookup',键))

        标签='typert.lookups.configure('+json.dumps(键,ensure_ascii=False)+')'
        return 注册表键工具.挂寿命(上下文,标签,装上,拆掉)

    def 登记(自身,上下文:上下文,键:str,提供方:dict)->object:
        '声明在本生命周期内必须稳定'
        #同一次寿命里，键和线路声明不能改口
        注册表键工具.校验段('查找键',键)
        注册表键工具.校验段('查找参数',提供方['parameter'])
        注册表键工具.校验线路名('查找线路字段',提供方['wire'])
        注册表键工具.校验非空('查找的宿主类型符号',提供方['hostTypeSymbol'])
        注册表键工具.校验非空('查找的线路类型符号',提供方['wireTypeSymbol'])
        if 键 in 自身.提供方表:
            注册表键工具.拒绝(f'类型化远程调用：查找 "{键}" 已经登记')
        声明={
            'key':键,
            'parameter':提供方['parameter'],
            'wire':提供方['wire'],
            'hostTypeSymbol':提供方['hostTypeSymbol'],
            'wireTypeSymbol':提供方['wireTypeSymbol'],
        }
        已知=自身.声明表.get(键)
        if 已知 is not None and (
            已知['parameter']!=声明['parameter']
            or 已知['wire']!=声明['wire']
            or 已知['hostTypeSymbol']!=声明['hostTypeSymbol']
            or 已知['wireTypeSymbol']!=声明['wireTypeSymbol']
        ):
            注册表键工具.拒绝(f'类型化远程调用：查找 "{键}" 在本次注册表寿命里改变了线路声明')
        #装上写入提供方，拆掉只删仍属于这次的条目
        拥有者={}
        条目={'provider':提供方,'owner':拥有者}
        声明表=自身.声明表
        提供方表=自身.提供方表
        变更=自身.变更

        def 装上():
            声明表[键]=声明
            提供方表[键]=条目
            变更.发出(注册表变更('lookup',键))

        def 拆掉():
            if 注册表键工具.引用相同才删(提供方表,键,条目):
                变更.发出(注册表变更('lookup',键))

        标签='typert.lookups.register('+json.dumps(键,ensure_ascii=False)+')'
        return 注册表键工具.挂寿命(上下文,标签,装上,拆掉)

class 上下文仓:
    '宿主 Context 提供方与客户端绑定器'
    def __init__(自身,报告:可调用):
        '创建变更源'
        自身.宿主表={}
        自身.宿主解析器表={}
        自身.客户端表={}
        自身.变更=变更源(报告)

    def 视图(自身,上下文:上下文)->上下文注册视图:
        '组装 Context 面'
        def 登记宿主提供方(键:str,提供方:dict)->object:
            return 自身.登记宿主(上下文,键,提供方)

        def 配置宿主解析器(键:str,解析器:可调用)->object:
            return 自身.配置宿主(上下文,键,解析器)

        def 登记客户端绑定器(键:str,绑定器:object)->object:
            return 自身.登记客户端(上下文,键,绑定器)

        def 取客户端(键:str)->object:
            条目=自身.客户端表.get(键)
            if 条目 is None:
                return None
            return 条目['provider']

        def 订阅上下文变更(监听器:可调用)->object:
            return 自身.变更.订阅(上下文,监听器)

        return 上下文注册视图(
            登记宿主提供方,配置宿主解析器,登记客户端绑定器,
            自身.取宿主,取客户端,订阅上下文变更,
        )

    def 取宿主(自身,键:str)->dict|None:
        '可能套上覆盖解析器，并保留 resource'
        条目=自身.宿主表.get(键)
        if 条目 is None:
            return None
        return 注册表键工具.套上覆盖(条目['provider'],自身.宿主解析器表.get(键),宿主保留)

    def 配置宿主(自身,上下文:上下文,键:str,解析器:可调用)->object:
        '重复配置则拒绝'
        注册表键工具.校验段('Context 键',键)
        if 键 in 自身.宿主解析器表:
            注册表键工具.拒绝(f'类型化远程调用：宿主 Context "{键}" 的解析器已经配置')

        def 解析标识(标识:object)->object:
            return 解析器(标识)

        条目={'provider':{'resolve':解析标识},'owner':{}}
        宿主解析器表=自身.宿主解析器表
        变更=自身.变更

        def 装上():
            宿主解析器表[键]=条目
            变更.发出(注册表变更('host-context',键))

        def 拆掉():
            if 注册表键工具.引用相同才删(宿主解析器表,键,条目):
                变更.发出(注册表变更('host-context',键))

        标签='typert.contexts.configureHost('+json.dumps(键,ensure_ascii=False)+')'
        return 注册表键工具.挂寿命(上下文,标签,装上,拆掉)

    def 登记宿主(自身,上下文:上下文,键:str,提供方:dict)->object:
        '校验线路后写入宿主表'
        注册表键工具.校验段('Context 键',键)
        注册表键工具.校验线路名('Context 线路字段',提供方['wire'])
        注册表键工具.校验非空('Context 线路类型符号',提供方['wireTypeSymbol'])
        return 自身.登记提供方(上下文,自身.宿主表,'host-context',键,提供方)

    def 登记客户端(自身,上下文:上下文,键:str,绑定器:object)->object:
        '写入客户端表'
        注册表键工具.校验段('Context 键',键)
        return 自身.登记提供方(上下文,自身.客户端表,'client-context',键,绑定器)

    def 登记提供方(自身,上下文:上下文,表:dict,种类:str,键:str,提供方:object)->object:
        '重复则拒绝'
        if 键 in 表:
            注册表键工具.拒绝(f'类型化远程调用：{种类} 提供方 "{键}" 已经登记')
        条目={'provider':提供方,'owner':{}}
        变更=自身.变更

        def 装上():
            表[键]=条目
            变更.发出(注册表变更(种类,键))

        def 拆掉():
            if 注册表键工具.引用相同才删(表,键,条目):
                变更.发出(注册表变更(种类,键))

        标签='typert.contexts.register('+json.dumps(键,ensure_ascii=False)+')'
        return 注册表键工具.挂寿命(上下文,标签,装上,拆掉)

class 资源仓:
    '资源种类的默认线路字段'
    def __init__(自身,报告:可调用):
        '创建变更源'
        自身.声明表={}
        自身.变更=变更源(报告)

    def 视图(自身,上下文:上下文)->资源注册视图:
        '组装资源注册表视图'
        def 登记声明(种类:str,声明:dict)->object:
            return 自身.登记(上下文,种类,声明)

        def 列出条目()->list:
            return [{'kind':种类,'field':条目['provider']['field']} for 种类,条目 in 自身.声明表.items()]

        def 订阅变更(监听器:可调用)->object:
            return 自身.变更.订阅(上下文,监听器)

        return 资源注册视图(登记声明,自身.取,列出条目,订阅变更)

    def 取(自身,种类:str)->dict|None:
        '按种类取声明，缺席为 None'
        条目=自身.声明表.get(种类)
        if 条目 is None:
            return None
        return 条目['provider']

    def 登记(自身,上下文:上下文,种类:str,声明:dict)->object:
        'global 保留。同一种已登记则拒绝'
        注册表键工具.校验段('资源种类',种类)
        if 种类==全局资源种类:
            注册表键工具.拒绝(f'类型化远程调用：资源种类 "{全局资源种类}" 保留给内建的全局资源')
        注册表键工具.校验线路名('资源字段',声明['field'])
        if 种类 in 自身.声明表:
            注册表键工具.拒绝(f'类型化远程调用：资源种类 "{种类}" 已经登记')
        条目={'provider':{'field':声明['field']},'owner':{}}
        声明表=自身.声明表
        变更=自身.变更

        def 装上():
            声明表[种类]=条目
            变更.发出(注册表变更('resource',种类))

        def 拆掉():
            if 注册表键工具.引用相同才删(声明表,种类,条目):
                变更.发出(注册表变更('resource',种类))

        标签='typert.resources.register('+json.dumps(种类,ensure_ascii=False)+')'
        return 注册表键工具.挂寿命(上下文,标签,装上,拆掉)
