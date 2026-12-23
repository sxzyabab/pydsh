from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段,字符串字段,列表字段,数字字段
from ..子智能体 import 子智能体配置非法,子智能体启动请求
from ..子智能体 import 无启动能力,工作目录工具
from .运行 import 启动acp运行,默认处置eof宽限毫秒,默认处置宽限毫秒
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体_acp插件']

配置=字典字段(字典结构={
    'providerName':字符串字段(默认值='acp'),
    'command':字符串字段(),#可执行文件必填
    'args':列表字段(字符串字段(),默认值=[]),
    'permission':字符串字段(默认值='reject'),
    'env':字典字段(键值结构=(字符串字段(),字符串字段()),默认值={}),
    'disposeEofGraceMs':数字字段(默认值=默认处置eof宽限毫秒),
    'disposeGraceMs':数字字段(默认值=默认处置宽限毫秒),
})

class acp提供方:
    '进程外 ACP 子体；不广告父侧启动能力'
    def __init__(自身,提供方名:str,规格:dict):
        '记下提供方名、能力与运行规格。规格为 dict'
        自身.名称=提供方名
        自身.能力=无启动能力
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:子智能体启动请求)->object:
        '启动 ACP 一次性跑。工作目录来自服务解析后的 request.cwd'
        规格=dict(自身._规格)
        规格['cwd']=工作目录工具.断言可用('subagent-acp','child cwd',请求.工作目录)
        return 启动acp运行(请求,规格)

class 子智能体_acp插件:
    '加载 ACP 提供方。配置为 dict'
    依赖=['subagents','subprocess']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        命令=str(配置值['command'] if 'command' in 配置值 else '').strip()
        if len(命令)==0:
            raise 子智能体配置非法('subagent-acp: 必须提供 command')
        提供方名=配置值['providerName'] if 'providerName' in 配置值 else 'acp'
        规格={
            'command':配置值['command'],
            'args':配置值['args'] if 'args' in 配置值 else [],
            'permission':配置值['permission'] if 'permission' in 配置值 else 'reject',
            'env':配置值['env'] if 'env' in 配置值 else {},
            'disposeEofGraceMs':配置值['disposeEofGraceMs'] if 'disposeEofGraceMs' in 配置值 else 默认处置eof宽限毫秒,
            'disposeGraceMs':配置值['disposeGraceMs'] if 'disposeGraceMs' in 配置值 else 默认处置宽限毫秒,
            'subprocess':上下文.subprocess,
        }
        上下文.subagents.登记提供方(acp提供方(提供方名,规格))

default=子智能体_acp插件
