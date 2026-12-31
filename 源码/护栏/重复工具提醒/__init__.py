'按智能体记住上一次工具调用。连续相同的调用命中阈值时，往决定上叠一条提醒，不拦截调用'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...模型后端.llm import 消息工具
lazy from . import 异常
lazy from .异常 import 重复工具提醒错误

if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...内核.作用域 import 作用域载体

__all__=['重复工具提醒配置','重复工具守卫','重复工具提醒插件','重复工具提醒错误']

class 重复工具提醒配置(BaseModel):
    '升序阈值、要跟踪和要放过的工具名通配，以及详细提醒里参数摘录的字符上限'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    阈值:tuple[int,...]=Field((3,5,8),alias='thresholds',min_length=1,description='逐档提醒的连续次数，升序')
    包含:tuple[str,...]=Field((),alias='include',description='只跟踪这些工具名通配，空表示全都跟踪')
    排除:tuple[str,...]=Field((),alias='exclude',description='放过这些工具名通配')
    参数预览字符:int=Field(500,alias='argumentsPreviewChars',ge=1,description='详细提醒里参数摘录的字符上限')

    @field_validator('阈值')
    @classmethod
    def 核对阈值(类,待验:tuple)->tuple:
        '每档至少两次、不得重复，收成升序'
        已排=sorted(待验)
        for 候选数 in 已排:
            if isinstance(候选数,bool) or not isinstance(候选数,int) or 候选数<2:
                raise ValueError(f'非法阈值 {候选数} — 每档必须是大于等于 2 的整数')
        if len(set(已排))!=len(已排):
            raise ValueError('`thresholds` 不得含重复项')
        return tuple(已排)

@数据类(frozen=True)
class 重复链:
    '这个智能体上一次被跟踪的调用，以及它已经连续出现了几次'
    调用键:str
    次数:int

插件来源={'kind':'repeat-tool-reminder'}#消息出处是线协议字段

#模型可见的提醒用英文，内容不改
温和提醒=(
    '你正在用完全相同的参数重复同一次工具调用。'
    '再次调用前请仔细分析上一次结果：如果任务'
    '尚未完成，请换一种做法或换一组参数，而不是'
    '重复这次调用。'
)


class 通配匹配工具:
    '把工具名通配收成整名匹配的正则'

    @staticmethod
    def 通配转正则(模式串:str)->re.Pattern:
        '星号匹配任意片段，其余字符按字面匹配，并且必须命中整个工具名'
        转义=re.escape(模式串).replace('\\*','.*')
        return re.compile('\\A'+转义+'\\Z')


class 重复工具守卫:
    '听后执行和步进前。链记在智能体内部数据上，清掉时写成 None'
    def __init__(自身,上下文:上下文,配置:重复工具提醒配置):
        '编译通配并订上两条瀑布'
        自身.阈值=配置.阈值
        自身.各档阈值=set(配置.阈值)
        自身.包含=[通配匹配工具.通配转正则(通配项) for 通配项 in 配置.包含]
        自身.排除=[通配匹配工具.通配转正则(通配项) for 通配项 in 配置.排除]
        自身.预览上限=配置.参数预览字符
        上下文.监听('tools/post-execute',自身.工具后)
        上下文.监听('agent/pre-step',自身.步进前)

    def 是否跟踪(自身,工具名:str)->bool:
        '包含表为空表示全都跟踪。排除表里的调用不计数，也不把链打断'
        if len(自身.包含)>0 and not any(模式.match(工具名) for 模式 in 自身.包含):
            return False
        return not any(模式.match(工具名) for 模式 in 自身.排除)

    def 观察(自身,执行:工具执行)->dict|None:
        '先推进次数，再看这次是不是该提醒。被拒绝的调用也算'
        智能体=执行.智能体
        if 智能体 is None:
            return None
        工具名=执行.工具名
        if not 自身.是否跟踪(工具名):
            return None
        规范串=紧凑json编码(执行.参数,True)
        调用键=紧凑json编码([工具名,规范串])
        既有链:重复链|None=获取内部数据(智能体,'重复工具提醒.链',None)
        次数=既有链.次数+1 if 既有链 is not None and 既有链.调用键==调用键 else 1
        设置内部数据(智能体,'重复工具提醒.链',重复链(调用键,次数))
        if 次数 not in 自身.各档阈值:
            return None
        if 次数==自身.阈值[0]:
            文本=温和提醒
        else:
            余下=len(规范串)-自身.预览上限
            摘录=规范串 if 余下<=0 else f'{规范串[:自身.预览上限]}… (+{余下} more chars)'
            文本=(
                '检测到重复的工具调用：\n'
                f'- 工具: {工具名}\n'
                f'- 连续调用次数: {次数}\n'
                f'- 参数: {摘录}\n'
                '这些重复调用没有推进任务。不要再用'
                '这些完全相同的参数调用此工具。查看最新结果，并选择'
                '不同的动作、不同的参数，或者在已经收集到足够'
                '证据时结束任务。'
            )
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{**插件来源,'form':'notice','summary':f'{工具名} × {次数}'},
        })

    def 工具后(自身,派发对象:作用域载体,执行:工具执行,结果:dict,下一步:可调用)->dict:
        '先计数再委托。提醒叠到拦截和继续两种决定上'
        提醒=自身.观察(执行)
        下游=下一步()
        if 提醒 is None:
            return 下游
        已有=下游['additionalContexts'] if 'additionalContexts' in 下游 else None
        上下文列表=[提醒]
        if 已有 is not None:
            上下文列表.extend(已有)
        if 下游['kind']=='block':
            return {
                'kind':'block',
                'feedback':下游['feedback'] if 'feedback' in 下游 else None,
                'additionalContexts':上下文列表,
            }
        结果决定=dict(下游)
        结果决定['additionalContexts']=上下文列表
        return 结果决定

    def 步进前(自身,派发对象:作用域载体,载荷:dict,下一步:可调用,*剩余:object)->dict:
        '这一步里有用户消息，就丢掉该智能体的链。然后原样进入下一步'
        智能体=载荷['agent'] if 'agent' in 载荷 else None
        if 智能体 is not None:
            消息列表=载荷['messages'] if 'messages' in 载荷 else ()
            for 消息 in 消息列表:
                出处=消息['source'] if type(消息) is dict and 'source' in 消息 else None
                if type(出处) is dict and 'kind' in 出处 and 出处['kind']=='user':
                    设置内部数据(智能体,'重复工具提醒.链',None)
                    break
        return 下一步()

class 重复工具提醒插件:
    '装上守卫'
    依赖=[]
    Config=重复工具提醒配置

    def __init__(自身,上下文:上下文,配置值:重复工具提醒配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '挂上守卫'
        重复工具守卫(自身.上下文,自身.配置值)

default=重复工具提醒插件
