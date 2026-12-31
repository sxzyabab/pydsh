'名册与默认预设的唯一持有者。所有名册远端读取都在这里发起'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类, replace as 替换字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...预设.智能体预设注册表 import 预设名册 as 宿主预设名册#空名册形状
lazy from . import 预设名册
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['名册快照','初始','名册存储']


@数据类(frozen=True)
class 名册快照:
    '名册这一份状态。frozen，部分更新用 替换字段 派生'
    状态:str
    失败说明:str
    预设条目:tuple
    编码工具开启:bool


初始=名册快照(状态='未载入',失败说明='',预设条目=(),编码工具开启=True)


class 名册存储:
    '名册与默认预设：读名册、记编码工具偏好、写默认，并把它同步到空白会话'
    def __init__(自身,上下文:上下文,同步默认预设:可调用):
        '从初始快照开始，再记下上下文与同步默认预设的回调'
        自身.上下文=上下文
        自身.同步默认预设=同步默认预设
        自身.快照=初始

    def 读快照(自身)->名册快照:
        '整份快照'
        return 自身.快照

    def 订名册(自身,监听:可调用)->可调用:
        '名册换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听('agent-preset/roster-changed',监听)

    def 替换快照(自身,新快照:名册快照):
        '整份换。相等就不换也不广播'
        if 新快照==自身.快照:
            return
        自身.快照=新快照
        自身.上下文.广播('agent-preset/roster-changed')

    def 刷新名册(自身):
        '读远端名册并发布。只由装配在启动与设置变更后调用，组件只读快照；空名册记为不可用，它是「这个部署没有声明预设」的部署状态而不是失败，所以不给失败说明；拒绝记为失败并留旧条目'
        try:
            名册=自身.上下文.agentPresets.远程列出()
        except Exception as 错误:
            if getattr(错误,'code',None)==预设名册.预设服务缺席代码:
                结果=True,宿主预设名册(())
            else:
                结果=False,预设名册.预设名册工具.取失败说明(错误)
        else:
            结果=True,名册
        if 结果[0] is not True:
            自身.替换快照(替换字段(自身.快照,状态='失败',失败说明=结果[1]))
            return
        条目列=结果[1].预设
        if len(条目列)==0:
            自身.替换快照(替换字段(自身.快照,状态='不可用',失败说明='',预设条目=()))
            return
        自身.替换快照(替换字段(
            自身.快照,状态='就绪',失败说明='',预设条目=tuple(条目列)))

    def 设编码工具(自身,开启:object):
        '记下编码工具偏好；关掉后默认预设由装配另行换掉'
        自身.替换快照(替换字段(自身.快照,编码工具开启=bool(开启)))

    def 设为默认(自身,标识:str):
        '写默认，重读名册，再把这次写入的标识同步到仍空白的会话'
        自身._保存(自身._写默认回调(标识),标识)

    def 换默认预设(自身):
        '编码工具关掉后，把被藏起来的默认换成标准预设'
        if 自身.快照.编码工具开启 is True:
            return
        表单=自身.上下文.configForms.get(预设名册.设置命名空间)
        快照=表单.读描述()
        if not isinstance(快照,dict):
            设置=None
        else:
            设置=预设名册.设置状态(可写=快照.get('writable') is True,修订=快照.get('revision'))
        if 设置 is None or 设置.可写 is not True or 设置.修订 is None:
            return
        默认条目=预设名册.预设名册工具.取默认条目(自身.快照.预设条目)
        if 默认条目 is None:
            return
        if 预设名册.预设名册工具.是编码工具预设(默认条目) is not True:
            return
        有标准=False
        for 预设条目 in 自身.快照.预设条目:
            if 预设条目.标识=='standard' and 预设名册.预设名册工具.是健康预设(预设条目):
                有标准=True
                break
        if 有标准 is not True:
            自身.替换快照(替换字段(
                自身.快照,
                失败说明='标准模式不可用，请恢复该模式或选择其他可用模式。',
            ))
            return
        自身._保存(自身._写默认回调('standard',设置.修订))

    def _保存(自身,写入:可调用,同步标识:str|None=None):
        '一次默认写入：写设置、重读名册、按需同步默认预设'
        失败说明=写入()
        自身.刷新名册()
        if 失败说明 is not None:
            自身.替换快照(替换字段(自身.快照,失败说明=失败说明))
            return
        if 同步标识 is None:
            return
        同步失败=自身.同步默认预设(同步标识)
        if 同步失败 is not None:
            自身.替换快照(替换字段(自身.快照,失败说明=同步失败))

    def _写默认回调(自身,标识:str,期望修订:int|None=None)->可调用:
        '把标识与期望修订收成一次写入。绑定方法，不捕获当轮状态'
        def 写入()->str|None:
            '按记下的标识与修订写默认'
            补丁={'selectedDefault':标识}
            设置=自身.上下文.获取服务('settings',False)
            if 设置 is None:
                return '设置还没上线：持久化写回未实现，暂时不能保存默认预设'
            try:
                if 期望修订 is None:
                    设置.合并用户节(预设名册.设置命名空间,补丁)
                else:
                    设置.合并用户节(预设名册.设置命名空间,补丁,期望修订)
            except Exception as 错误:
                return 预设名册.预设名册工具.取失败说明(错误)
            return None
        return 写入
