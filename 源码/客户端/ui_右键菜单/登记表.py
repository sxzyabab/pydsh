'按目标排序解析菜单。关掉或卸插件时取消还在查的元数据'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from urllib.parse import quote as 编码组件
from .异常 import 右键菜单错误

__all__=[
    '菜单登记表','菜单解析','提供方规格','读提供方规格',
]

可复制字段=(
    'commandId','disabled','icon','danger','separatorBefore','afterContent',
)#展示字段原样带走，run 与 failureLabel 留在回调表


def 编码段(文本:object)->str:
    '逐段编码，避免 id 里的斜杠串到路径上'
    return 编码组件(str(文本),safe="-_.!~*'()")


@数据类(frozen=True)
class 提供方规格:
    '一条登记的只读形状。观察缺席就是 None'
    标识:str
    目标种类:str
    顺序:int
    解析:object
    观察:object=None


def 读提供方规格(输入:object)->提供方规格:
    '''外部协议只在这里读一次。
    输入不是 dict 时抛 TypeError。
    id、target、order、resolve 必须给出，缺了就是 KeyError。
    observe 缺席或为 None 时没有，其余键忽略。
    '''
    if type(输入) is not dict:
        raise TypeError('菜单贡献必须是 dict')
    观察=输入.get('observe')
    return 提供方规格(
        标识=输入['id'],
        目标种类=输入['target'],
        顺序=输入['order'],
        解析=输入['resolve'],
        观察=观察,
    )


@数据类(frozen=True)
class 菜单解析:
    '一次出现：选择与拆除。展示由登记表通过回调推进'
    选择:object
    拆除:object


class 菜单提供方:
    '一条登记。回调表记这次出现挂上的监听'
    def __init__(自身,规格:提供方规格):
        自身.规格=规格
        自身.回调=[]


class 菜单登记表:
    '没有界面。每次打开只捕获当时已登记的提供方'
    def __init__(自身,失败:可调用):
        '失败回调收一条可选说明'
        自身.失败=失败
        自身.提供方表={}
        自身.出现=set()
        自身.已拆除=False

    def 登记(自身,输入:object)->可调用:
        '登记后续打开要用的提供方。同一目标下 id 重复则拒绝。返回拆除器'
        if 自身.已拆除:
            raise 右键菜单错误('菜单登记表已经拆除，不能再登记')
        规格=读提供方规格(输入)
        键=编码段(规格.目标种类)+'/'+编码段(规格.标识)
        if 键 in 自身.提供方表:
            raise 右键菜单错误('同样的菜单贡献登记了两次：'+键)
        提供方=菜单提供方(规格)
        自身.提供方表[键]=提供方

        def 拆除():
            '卸掉这一条，并撤回它挂上的监听'
            if 键 not in 自身.提供方表:
                return
            del 自身.提供方表[键]
            for 回调 in list(提供方.回调):
                回调()

        return 拆除

    def 解析(自身,目标:dict,变了:可调用)->菜单解析:
        '独立的一次菜单。返回选择与拆除；展示变化通过 变了 推给调用方'
        if 自身.已拆除:
            raise 右键菜单错误('菜单登记表已经拆除，不能再解析')
        已解析={}
        回调表={}
        排序=[]
        for 提供方 in 自身.提供方表.values():
            if 提供方.规格.目标种类==目标['kind']:
                排序.append((
                    提供方.规格.顺序,提供方.规格.标识,提供方,
                ))
        排序.sort()
        提供方列=[]
        for 项 in 排序:
            提供方列.append(项[2])
        清理=[]
        已卸=False

        def 刷新():
            '按登记顺序拼出还活着的展示，交给调用方'
            列=[]
            for 提供方 in 提供方列:
                if 提供方 in 已解析:
                    列.extend(已解析[提供方])
            变了(列)

        def 拆除():
            '丢掉回调。重复调用无事'
            nonlocal 已卸
            if 已卸:
                return
            已卸=True
            for 卸 in 清理:
                卸()
            回调表.clear()
            自身.出现.discard(拆除)

        自身.出现.add(拆除)
        for 提供方 in 提供方列:
            动作号=[]

            def 清空(提供方:菜单提供方=提供方,动作号:list=动作号):
                '这一提供方的旧动作全部拿掉'
                for 号 in 动作号:
                    if 号 in 回调表:
                        del 回调表[号]
                动作号.clear()
                if 提供方 in 已解析:
                    del 已解析[提供方]
                刷新()

            def 准备(提供方:菜单提供方=提供方,动作号:list=动作号,清空:可调用=清空):
                '重新解析这一提供方。动作先归一，再换展示'

                def 接纳(动作列:object):
                    '投影成展示。路径重复或字段缺失都让这一轮失败'
                    下一={}

                    def 投影(动作:dict,父路径:str)->dict:
                        '去掉 run 与 failureLabel，id 改成编码路径'
                        号=父路径+'/'+编码段(动作['id'])
                        if 号 in 下一:
                            raise 右键菜单错误(
                                '同样的菜单动作出现了两次：'+号)
                        下一[号]=动作
                        视图={'id':号,'label':动作['label']}
                        for 字段 in 可复制字段:
                            if 字段 in 动作 and 动作[字段] is not None:
                                视图[字段]=动作[字段]
                        子=动作.get('children')
                        if 子 is not None:
                            子视图=[]
                            for 孩子 in 子:
                                子视图.append(投影(孩子,号))
                            视图['children']=子视图
                        return 视图

                    视图列=[]
                    for 动作 in 动作列:
                        视图列.append(投影(
                            动作,编码段(提供方.规格.标识)))
                    for 号 in 动作号:
                        if 号 in 回调表:
                            del 回调表[号]
                    动作号.clear()
                    for 号 in 下一:
                        回调表[号]=下一[号]
                        动作号.append(号)
                    已解析[提供方]=视图列
                    刷新()

                try:
                    接纳(提供方.规格.解析(目标['value'],None))
                except Exception:
                    #贡献方是外部插件，坏一份不能拖垮整张菜单
                    清空()
                    自身.失败(None)

            订阅=[]

            def 撤回(订阅:list=订阅,清空:可调用=清空):
                '提供方卸下时清展示'
                for 退订 in list(订阅):
                    退订()
                订阅.clear()
                清空()

            提供方.回调.append(撤回)

            def 清理这一条(提供方:菜单提供方=提供方,撤回:可调用=撤回):
                '这次出现结束时卸监听'
                if 撤回 in 提供方.回调:
                    提供方.回调.remove(撤回)
                撤回()

            清理.append(清理这一条)
            try:
                if 提供方.规格.观察 is not None:
                    for 输入源 in 提供方.规格.观察(目标['value']):
                        订阅.append(输入源.subscribe(准备))
                准备()
            except Exception:
                #观察源列表也可能来自外部插件，失败只提示一次
                自身.失败(None)

        def 选择(号:object):
            '只执行一次。禁用、有子菜单、已拆除的都不跑'
            if 号 not in 回调表:
                return
            动作=回调表[号]
            if 'disabled' in 动作 and 动作['disabled']:
                return
            if 'children' in 动作 and 动作['children'] is not None:
                return
            跑=动作.get('run')
            说明=动作.get('failureLabel')
            拆除()
            if 跑 is None:
                return
            try:
                跑()
            except Exception:
                #动作失败只在提示里说，不回抛到渲染线程
                自身.失败(说明)

        return 菜单解析(选择=选择,拆除=拆除)

    def 拆除(自身):
        '取消每一次出现，之后不许再登记'
        if 自身.已拆除:
            return
        自身.已拆除=True
        for 拆除 in list(自身.出现):
            拆除()
        自身.提供方表.clear()
