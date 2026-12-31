'命令注册、规范化默认绑定与同步分发'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.线程调度 import 线程调度器#合并同一轮里的多次重算
lazy from .异常 import 快捷键错误,抛出重复快捷键命令
lazy from .协议 import (
    绑定问题,
    绑定键,
    有效快捷键,
    初始快捷键配置,
    Web绑定是否准入,
    规范化绑定,
    绑定重叠,
    呈现绑定,
    解析快捷键默认,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['注册表状态','快捷键注册表']


@数据类
class 注册表状态:
    '命令目录与已接受配置的联合快照'
    目录:list
    配置:dict


class 快捷键注册表:
    '应用命令注册表。适配器拥有监听器，功能插件拥有动作'
    def __init__(自身,上下文:上下文,运行时:str,平台:str,配置:dict|None=None):
        '播种目录与配置。状态长在注册表上，变化走 context 广播'
        自身.上下文=上下文
        自身.runtime=运行时
        自身.platform=平台
        if 配置 is None:#缺省就绪空配置
            配置={**初始快捷键配置(),'status':'ready'}
        自身.命令表={}
        自身.固定表={}
        自身.冲突表={}
        自身.绑定表={}
        自身.状态=注册表状态(目录=[],配置=配置)
        自身.固定目录=[]
        自身.刷新已排=False#合并窗口是否已经排上
        自身.待刷新配置=None#这一轮里最后一次显式给出的配置

    def 读状态(自身)->注册表状态:
        '目录与配置的联合快照。两次变化之间是同一个对象'
        return 自身.状态

    def 读目录(自身)->list:
        '当前可编辑目录行'
        return 自身.状态.目录

    def 读配置(自身)->dict:
        '当前已接受配置'
        return 自身.状态.配置

    def 读固定目录(自身)->list:
        '当前固定目录行'
        return 自身.固定目录

    def 订状态(自身,监听:可调用)->可调用:
        '把 shortcuts/changed 转成无参回调，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听('shortcuts/changed',变化)

    def 订固定目录(自身,监听:可调用)->可调用:
        '固定目录与目录同一次广播，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听('shortcuts/changed',变化)

    def 变了(自身):
        '一次重算广播一次'
        自身.上下文.广播('shortcuts/changed')

    def definitions(自身)->list:
        '供存储校验的可序列化活跃目录，不含回调与本地化标签'
        表=[]
        for 命令 in 自身.命令表.values():
            表.append({'id':命令['id'],'defaults':命令['defaults']})
        for 命令 in 自身.固定表.values():
            表.append({'id':命令['id'],'defaults':{},'fixed':命令['bindings']})
        return 表

    def registerFixed(自身,命令:dict)->可调用:
        '注册只读输入动作，其键不可分配给可编辑命令'
        标识=命令['id']
        if 标识 in 自身.固定表 or 标识 in 自身.命令表:
            抛出重复快捷键命令(标识)
        for 候选项 in 命令['bindings']:
            规范化绑定(候选项,自身.platform)
        自身.固定表[标识]=命令
        自身.请求刷新()

        def 拆除():
            '幂等拆除这一份固定命令'
            if 自身.固定表.get(标识) is not 命令:
                return
            del 自身.固定表[标识]
            自身.请求刷新()

        return 拆除

    def 刷新固定标签(自身):
        '重算固定目录行'
        行表=[]
        for 命令 in 自身.固定表.values():
            行表.append({
                'id':命令['id'],
                'label':命令['label'](),
                'keys':命令['keys'],
                'group':命令['group'],
                'bindings':[规范化绑定(项,自身.platform) for 项 in 命令['bindings']],
            })
        自身.固定目录=行表

    def configure(自身,配置:dict):
        '原子发布已接受偏好与全部派生标签'
        当前=自身.读配置()
        if 配置['revision']==当前['revision'] and 配置['status']==当前['status'] and 配置['error']==当前['error']:
            return
        自身.请求刷新(配置)

    def register(自身,命令:dict)->可调用:
        '在检查各平台与壳的默认后原子注册'
        标识=命令['id']
        if 标识 in 自身.命令表 or 标识 in 自身.固定表:
            抛出重复快捷键命令(标识)
        #每个壳和平台的默认都要能放下，才放进命令表
        for 运行时 in ('desktop','web'):
            for 平台 in ('macos','windows','linux'):
                候选=解析快捷键默认(命令,运行时,平台)
                if 候选 is None:
                    continue
                绑定=规范化绑定(候选,平台)
                if 运行时=='web' and not Web绑定是否准入(绑定,平台):
                    raise 快捷键错误('不支持的网页快捷键：'+标识)
                if 绑定问题(绑定,运行时,平台) is not None:
                    raise 快捷键错误('预留的快捷键默认值：'+标识)
                for 已有 in 自身.命令表.values():
                    他候选=解析快捷键默认(已有,运行时,平台)
                    if 他候选 is None:
                        continue
                    if 绑定重叠(绑定,规范化绑定(他候选,平台)):
                        raise 快捷键错误('快捷键默认值冲突：'+标识+' 与 '+已有['id']+'（'+运行时+':'+平台+'）')
        自身.命令表[标识]=命令
        自身.请求刷新()

        def 拆除():
            '幂等拆除这一份命令'
            if 自身.命令表.get(标识) is not 命令:
                return
            del 自身.命令表[标识]
            自身.请求刷新()

        return 拆除

    def 请求刷新(自身,配置:dict|None=None):
        '同一轮里的多次登记只重算一次。目录与固定目录各发一次，不逐条发'
        if 配置 is not None:#显式配置以最后一次为准
            自身.待刷新配置=配置
        if 自身.刷新已排:
            return
        自身.刷新已排=True
        线程调度器.排微任务(自身.执行刷新)

    def 执行刷新(自身):
        '合并窗口到点，按这一轮最后的配置重算一次'
        自身.刷新已排=False
        配置=自身.待刷新配置
        自身.待刷新配置=None
        自身.refreshLabels(配置)

    def refreshLabels(自身,配置:dict|None=None):
        '偏好、命令或语言变化时重算有效绑定'
        if 配置 is None:
            配置=自身.读配置()
        自身.绑定表.clear()
        自身.冲突表.clear()
        行表=有效快捷键(自身.definitions(),配置['document'],自身.runtime,自身.platform)
        目录=[]
        #还在 loading 时不启用；冲突绑定只进冲突表
        for 行 in 行表:
            命令=自身.命令表[行['id']]
            启用=配置['status']!='loading' and 行['issue'] is None and len(行['conflicts'])==0
            if 启用 and 行['binding'] is not None:
                自身.绑定表[绑定键(行['binding'])]=命令
            if 配置['status']!='loading' and 行['issue'] is None and len(行['conflicts'])>0 and 行['binding'] is not None:
                自身.冲突表[绑定键(行['binding'])]=命令
            呈现=呈现绑定(行['binding'],自身.platform)
            目录.append({
                'id':行['id'],
                'label':命令['label'](),
                'aliases':命令['aliases'],
                'keys':呈现['keys'],
                'aria':呈现['aria'] if 启用 else None,
                'binding':行['binding'],
                'modified':行['modified'],
                'conflicts':行['conflicts'],
                'issue':行['issue'],
            })
        自身.状态=注册表状态(目录=目录,配置=配置)
        自身.刷新固定标签()
        自身.变了()

    def invoke(自身,标识:str,上下文:dict):
        '调用原生菜单选择，独立于可选键绑定'
        命令=自身.命令表.get(标识)
        if 命令 is None:
            return
        模态=上下文['modal']
        if 模态 is not None and 模态 not in 命令['modals']:
            return
        结果=命令['resolve']({**上下文,'source':'menu'})
        if 结果['status']=='handled':
            结果['run']()

    def dispatch(自身,手势:dict,上下文:dict,消费:可调用)->dict:
        'Windows 与 macOS 桌面绑定覆盖局部区域和模态，与配置来源无关'
        if 手势['defaultPrevented'] or 手势['composing']:
            return {'status':'pass'}
        修饰=[项 for 项 in ('control','alt','shift','meta') if 手势[项]]
        对键材料={'code':手势['code'],'modifiers':修饰}
        if 手势.get('secondCode') is not None:
            对键材料['secondCode']=手势['secondCode']
        对键=绑定键(对键材料)
        if 对键 in 自身.绑定表 or 对键 in 自身.冲突表:
            键=对键
        else:
            键=绑定键({'code':手势['code'],'modifiers':修饰})
        命令=自身.绑定表.get(键)
        if 命令 is None:
            命令=自身.冲突表.get(键)
        优先=自身.runtime=='desktop' and (自身.platform=='windows' or 自身.platform=='macos')
        #有次键按和弦对，否则回落单键；冲突只拦住，不执行
        if 命令 is None or (not 优先 and 上下文['region'] not in 命令['regions']):
            return {'status':'pass'}
        if not 优先 and 上下文['region']=='terminal' and 手势['control'] and not 手势['meta'] and not 手势['alt'] and not 手势['shift'] and 手势['code'] in ('KeyW','KeyR'):#终端 Ctrl+W/R 仍留给终端
            return {'status':'pass'}
        if 键 not in 自身.绑定表:
            消费()
            return {'status':'blocked','commandId':命令['id'],'reason':'conflict'}
        if not 优先 and 上下文['modal'] is not None and 上下文['modal'] not in 命令['modals']:
            消费()
            return {'status':'blocked','commandId':命令['id'],'reason':'modal'}
        解析=命令['resolve'](上下文)
        if 解析['status']=='pass':
            return 解析
        消费()
        if 解析['status']=='blocked':
            return {**解析,'commandId':命令['id']}
        if not 手势['repeat']:
            解析['run']()
        return {'status':'handled','commandId':命令['id']}
