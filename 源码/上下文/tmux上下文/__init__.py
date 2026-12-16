'可选加入的请求准备 tmux 位置上下文。读数是写入会话的位置文本，稳定状态是去掉回合前导后用来比较是否变化的部分'
import os
from ...基础设施.通用工具 import 当前毫秒
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.schemastery import 数字字段
from ...模型后端.llm import 创建用户消息

__all__=['包名','tmux上下文插件','配置']

包名='@deepseek-ai/dsh-tmux-context'
配置={#非法值使插件加载失败
    'refreshIntervalMs':数字字段(),#省略或 0 则每次合格变化都注入；否则是两次注入的最小间隔
}
获取进程号=os.getpid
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
安全整数上限=9007199254740991#外来 JSON Number.MAX_SAFE_INTEGER

def 编码诊断值(待编码值):
    '诊断用紧凑 JSON'
    return 紧凑json编码(待编码值)

def 查询窗格位置(外壳,日志器,进程号,信号):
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
        结果=外壳.运行(外壳.解析({'command':命令}))
    except Exception as 错误:
        日志器.警告(f'tmux 位置查询失败：{错误}；本回合不注入位置')
        return None
    if 结果['exitCode']!=0:
        return None
    首行=结果['stdout']['text'].split('\n',1)[0]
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
    return {
        'sessionName':会话名,
        'windowIndex':窗口序号,
        'windowName':窗口名,
        'paneIndex':窗格序号,
        'paneId':窗格标识,
        'windowActive':窗口活动,
        'paneActive':窗格活动,
        'windowLayout':窗口布局,
    }

def 渲染状态(位置):
    '渲染稳定的 tmux 状态块：读数里用来做变化抑制比较的那部分。排除回合前导，因此再注入只看 tmux 状态变没变'
    return ('会话 '+位置['sessionName']+'，'
        +'窗口 '+位置['windowIndex']+' '+编码诊断值(位置['windowName'])+'，'#窗口名用 JSON 引号
        +'窗格 '+位置['paneIndex']+' '+位置['paneId']+'\n'
        +'窗口活动='+位置['windowActive']+'，窗格活动='+位置['paneActive']+'，'
        +'布局 '+位置['windowLayout'])

def 渲染读数(位置,回合):
    '渲染完整持久读数，含易变的回合前导'
    return 读数前缀+str(回合)+'）：\n'+渲染状态(位置)

def 校验刷新间隔(刷新间隔毫秒):
    '拒绝无法表示精确已过毫秒数目的刷新间隔'
    if 刷新间隔毫秒 is None:
        return
    if isinstance(刷新间隔毫秒,bool):#布尔不算整数
        raise TypeError('tmux-context：refreshIntervalMs 必须是非负安全整数，实际得到 '+str(刷新间隔毫秒))
    if isinstance(刷新间隔毫秒,int):
        合法=abs(刷新间隔毫秒)<=安全整数上限
    elif isinstance(刷新间隔毫秒,float) and 刷新间隔毫秒.is_integer():
        合法=abs(刷新间隔毫秒)<=安全整数上限
    else:
        合法=False
    if (not 合法) or 刷新间隔毫秒<0:
        raise TypeError('tmux-context：refreshIntervalMs 必须是非负安全整数，实际得到 '+str(刷新间隔毫秒))

class tmux上下文插件:
    '在 ctx 生命周期内登记一条前置的 pre-step 监听器。刷新间隔非法时抛出'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文,配置值=None):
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
        def 重放状态(状态,事件):
            '从本插件注入抽出稳定状态块'
            if 事件['type']!='user/message':
                return 状态
            出处=事件['data']['source'] if 'source' in 事件['data'] else None
            if not isinstance(出处,dict) or 出处['kind']!='tmux-context':
                return 状态
            内容=事件['data']['content']
            内容块=内容[0] if 内容 else None
            if 内容块 is None or 内容块['type']!='text':
                return 状态
            正文=内容块['text']
            换行=正文.find('\n')
            稳定='' if 换行==-1 else 正文[换行+1:]
            return {'state':稳定,'time':事件['time']}
        def 返回初始状态(会话头=None):
            '尚无注入'
            return None
        上下文.sessionProjections.登记({
            'key':'tmuxContext',
            'stateVersion':1,
            'init':返回初始状态,
            'apply':重放状态,
        })
        def 监听预步骤(派发对象,载荷,下一步):
            '瀑布 pre-step：先跑后续，再在合格首步注入 tmux 位置'
            决策=下一步()
            if 决策['kind']=='reject' or 载荷['step']!=1:
                return 决策
            外壳=上下文.获取服务('shell')
            if 外壳 is None:
                return 决策
            智能体=载荷['agent']
            先前=上下文.sessionProjections.状态(智能体.session,'tmuxContext')
            if 刷新间隔毫秒 is not None and 刷新间隔毫秒>0 and 先前 is not None:
                现在=当前毫秒()
                if 现在>=先前['time'] and 现在-先前['time']<刷新间隔毫秒:
                    return 决策
            位置=查询窗格位置(外壳,上下文.日志,获取进程号(),载荷['signal'] if 'signal' in 载荷 else None)
            if 位置 is None:
                return 决策
            状态=渲染状态(位置)
            if 先前 is not None and 先前['state']==状态:
                return 决策
            文本=渲染读数(位置,载荷['turn'])
            下游消息=决策['messages'] if 'messages' in 决策 else []
            #位置快照插在后续监听器的消息前面
            消息列表=[
                创建用户消息({
                    'content':[{'type':'text','text':文本}],
                    'source':{'kind':'tmux-context','form':'snapshot','sections':[{'name':'tmux-context','text':文本}]},
                }),
            ]+list(下游消息 or [])
            return {'kind':'enter','messages':消息列表}
        上下文.监听('agent/pre-step',监听预步骤,{'前置':True})

default=tmux上下文插件
