'可选加入的请求准备 tmux 位置上下文。读数是写入会话的位置文本，稳定状态是去掉回合前导后用来比较是否变化的部分'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 当前毫秒
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 是否整值数
from ...依赖.schemastery import 数字字段
from ...模型后端.llm import 消息工具
from ...会话.会话投影 import 投影定义
from ...命令.命令 import 命令请求
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件
    from ...内核.作用域 import 作用域载体

__all__=['包名','tmux上下文插件','配置']

包名='@deepseek-ai/dsh-tmux-context'
配置={#非法值使插件加载失败
    'refreshIntervalMs':数字字段(),#省略或 0 则每次合格变化都注入；否则是两次注入的最小间隔
}
位置字段表=(#display-message -p 字段顺序；不含窗格像素尺寸
    '#{session_name}',#会话名
    '#{window_index}',#窗口序号
    '#{window_name}',#窗口名
    '#{pane_index}',#窗格序号
    '#{pane_id}',#窗格 id（如 %1）
    '#{window_active}',#窗口是否活动
    '#{pane_active}',#窗格是否活动
    '#{window_layout}',#窗格树布局串
)
读数前缀='tmux 位置（回合 '#易变的回合前导，比较变化时要剥掉
字段分隔='\\t'#传给 tmux 的字面 \t；tmux 不解释 C 转义，再在这里拆回

@数据类(frozen=True)
class 窗格位置:
    '本进程所在 tmux 窗格的一次读数'
    会话名:str
    窗口序号:str
    窗口名:str
    窗格序号:str
    窗格标识:str
    窗口活动:str
    窗格活动:str
    窗口布局:str

@数据类(frozen=True)
class tmux投影状态:
    '投影记下的稳定状态块与注入时刻。检查点出入仍用原键'
    状态:str
    时刻:int

    def 转字典(自身)->dict:
        '写成会话投影检查点字典'
        return {'state':自身.状态,'time':自身.时刻}

def 编码诊断值(待编码值:object)->str:
    '诊断用紧凑 JSON'
    return 紧凑json编码(待编码值)

def 查询窗格位置(外壳:object,日志器:object,进程号:int,信号:object)->窗格位置|None:
    '经 bash seam 读本进程的 tmux 位置；本进程并非真正跑在 tmux 窗格里或查询失败时为 None。单凭 $TMUX_PANE 不够：继承环境会读成「不在 tmux」。执行器拒绝是查询失败，不是回合失败'
    格式=字段分隔.join(位置字段表)
    #先确认本进程 tty 就是这个窗格，再打出位置字段
    命令='\n'.join([
        '[ -n "$TMUX_PANE" ] || exit 1',
        'self_tty=$(ps -o tty= -p '+str(进程号)+" | tr -d ' ')",
        '[ -n "$self_tty" ] || exit 1',
        'pane_tty=$(tmux display-message -t "$TMUX_PANE" -p \'#{pane_tty}\') || exit 1',
        '[ "$pane_tty" = "/dev/$self_tty" ] || exit 1',
        "exec tmux display-message -t \"$TMUX_PANE\" -p '"+格式+"'",
    ])
    try:
        结果=外壳.运行(外壳.解析(命令请求(命令)))
    except Exception as 错误:
        日志器.警告(f'tmux 位置查询失败：{错误}；本回合不注入位置')
        return None
    if 结果.退出码!=0:
        return None
    首行=结果.标准输出.文本.split('\n',1)[0]
    部件列表=首行.split(字段分隔)
    if len(部件列表)!=len(位置字段表):
        return None
    会话名=部件列表[0]
    窗口序号=部件列表[1]
    窗口名=部件列表[2]
    窗格序号=部件列表[3]
    窗格标识=部件列表[4]
    窗口活动=部件列表[5]
    窗格活动=部件列表[6]
    窗口布局=部件列表[7]
    if len(窗格标识)==0:
        return None
    return 窗格位置(会话名,窗口序号,窗口名,窗格序号,窗格标识,窗口活动,窗格活动,窗口布局)

def 渲染状态(位置:窗格位置)->str:
    '渲染稳定的 tmux 状态块：读数里用来做变化抑制比较的那部分。排除回合前导，因此再注入只看 tmux 状态变没变'
    return ('会话 '+位置.会话名+'，'
        +'窗口 '+位置.窗口序号+' '+编码诊断值(位置.窗口名)+'，'#窗口名用 JSON 引号
        +'窗格 '+位置.窗格序号+' '+位置.窗格标识+'\n'
        +'窗口活动='+位置.窗口活动+'，窗格活动='+位置.窗格活动+'，'
        +'布局 '+位置.窗口布局)

def 渲染读数(位置:窗格位置,回合:object)->str:
    '渲染完整持久读数，含易变的回合前导'
    return 读数前缀+str(回合)+'）：\n'+渲染状态(位置)

def 校验刷新间隔(刷新间隔毫秒:object):
    '拒绝非整数或负的刷新间隔'
    if 刷新间隔毫秒 is None:
        return
    if (not 是否整值数(刷新间隔毫秒)) or 刷新间隔毫秒<0:
        raise TypeError('tmux-context：refreshIntervalMs 必须是非负整数，实际得到 '+str(刷新间隔毫秒))

class tmux上下文插件:
    '在 ctx 生命周期内登记一条前置的 pre-step 监听器。刷新间隔非法时抛出'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        刷新间隔毫秒=配置值['refreshIntervalMs'] if 'refreshIntervalMs' in 配置值 else None
        校验刷新间隔(刷新间隔毫秒)
        def 重放状态(状态:dict,事件:会话事件)->dict:
            '从本插件注入抽出稳定状态块'
            if 事件.类型!='user/message':
                return 状态
            出处=事件.数据['source'] if 'source' in 事件.数据 else None
            if not isinstance(出处,dict) or 出处['kind']!='tmux-context':
                return 状态
            内容=事件.数据['content']
            内容块=内容[0] if 内容 else None
            if 内容块 is None or 内容块['type']!='text':
                return 状态
            正文=内容块['text']
            换行=正文.find('\n')
            稳定='' if 换行==-1 else 正文[换行+1:]
            return tmux投影状态(稳定,事件.时间戳).转字典()
        def 返回初始状态(会话头:object|None=None):
            '尚无注入'
            return None
        上下文.sessionProjections.登记(投影定义(
            'tmuxContext',1,None,返回初始状态,重放状态,
        ))
        def 监听预步骤(派发对象:作用域载体,载荷:dict,下一步:可调用)->dict:
            '瀑布 pre-step：先跑后续，再在合格首步注入 tmux 位置'
            决策=下一步()
            if 决策['kind']=='reject' or 载荷['step']!=1:
                return 决策
            外壳=上下文.获取服务('shell')
            if 外壳 is None:
                return 决策
            智能体=载荷['agent']
            先前原始=上下文.sessionProjections.状态(智能体.session,'tmuxContext')
            先前=None
            if 先前原始 is not None:
                先前=tmux投影状态(先前原始['state'],先前原始['time'])
            if 刷新间隔毫秒 is not None and 刷新间隔毫秒>0 and 先前 is not None:
                现在=当前毫秒()
                if 现在>=先前.时刻 and 现在-先前.时刻<刷新间隔毫秒:
                    return 决策
            位置=查询窗格位置(外壳,上下文.日志,os.getpid(),载荷['signal'] if 'signal' in 载荷 else None)
            if 位置 is None:
                return 决策
            状态=渲染状态(位置)
            if 先前 is not None and 先前.状态==状态:
                return 决策
            文本=渲染读数(位置,载荷['turn'])
            下游消息=决策['messages'] if 'messages' in 决策 else []
            #位置快照插在后续监听器的消息前面
            消息列表=[
                消息工具.创建用户消息({
                    'content':[{'type':'text','text':文本}],
                    'source':{'kind':'tmux-context','form':'snapshot','sections':[{'name':'tmux-context','text':文本}]},
                }),
            ]+list(下游消息 or [])
            return {'kind':'enter','messages':消息列表}
        上下文.监听('agent/pre-step',监听预步骤,{'前置':True})

default=tmux上下文插件
