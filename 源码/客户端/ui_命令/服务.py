from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from .异常 import 命令错误
from ...依赖.cordis import 服务
from ...基础设施.通用工具 import 获取内部数据
from ...工具.值 import 带值弱映射
from ..ui_基础界面组件 import 名次匹配
from .呈现 import 分区行名,宿主面
from .解析 import 第一方命令名
from .目录 import 命令目录
from .弹出层 import 弹出选定控制器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储
    from ...交互.命令 import 命令描述记录,命令执行回执

__all__=['命令界面运行时']

def 空白下标(文本:str)->int:
    '第一个空白的下标。没有则 -1'
    序=0
    while 序<len(文本):
        if 文本[序].isspace():
            return 序
        序+=1
    return -1

def 会话标识(会话:object)->str:
    '触发源传来的投影是 dict，会话面是对象'
    if isinstance(会话,dict):
        return 会话['sessionId']
    return 会话.sessionId

class 命令界面运行时(服务):
    '斜杠命令面：按会话的目录、客户端贡献、宿主装饰，以及每场会话的弹出'
    依赖=['inputTriggers','sessions','commands','agents']

    def __init__(自身,上下文:上下文,配置:object=None):
        '以 commandUi 挂上，并登记斜杠源'
        super().__init__(上下文,'commandUi')
        自身.贡献={}
        自身.装饰={}
        自身.弹出=带值弱映射()
        def 拉目录(会话标识值:str)->list:
            '向这场会话的宿主要命令目录。子智能体给空表'
            会话面=自身.会话面()
            if 会话面.subagentAddress(会话标识值) is not None:
                return []
            if 会话面.binding(会话标识值) is None:
                raise 命令错误('command catalog requires a retained session "'+str(会话标识值)+'"')
            def 读取(引用:object)->tuple:
                '历史已经打开才列命令'
                状态=引用.binding.session.读快照()
                if 状态.打开状态!='open':
                    if 状态.打开错误 is not None:
                        raise 状态.打开错误
                    raise 命令错误('session "'+str(会话标识值)+'" is not open')
                智能体=上下文.agents.获取(会话标识值)
                return 上下文.commands.列出(智能体)
            return 会话面.using(会话标识值,{'source':'commandCatalog'},读取)
        自身.目录=命令目录(拉目录)
        触发=上下文.获取服务('inputTriggers')
        if 触发 is None:
            raise 命令错误('ui-commands: slash service unavailable')
        def 登记源()->object:
            '登记 / 命令源'
            def 预热(会话:object):
                '会话作用域出现时预热目录'
                自身.目录.预热(会话标识(会话))
            return 触发.registerSource({
                'trigger':'/',
                'name':'command',
                'candidates':自身.候选,
                'onPick':自身.派发,
                'matchSpace':自身.匹配空格,
                'matchClaim':自身.匹配认领,
                'matchEnter':自身.匹配回车,
                'warm':预热,
            })
        上下文.副作用(登记源,'command: slash source')
        #宿主目录变了就软失效。这场会话的预设变了就丢掉旧目录
        def 订目录变更()->可调用:
            '宿主目录变了就软失效'
            def 目录变更(*位置参数:object):
                '重拉已碰过的会话'
                自身.目录.全部失效()
            return 上下文.监听('commands/change',目录变更)
        上下文.副作用(订目录变更,'command: commands/change')
        def 订预设()->可调用:
            '这场会话的预设变了就丢掉旧目录'
            def 预设选定(标识:str,*位置参数:object):
                '重置这一场'
                自身.目录.重置会话(标识)
            return 上下文.监听('agent-preset/selected',预设选定)
        上下文.副作用(订预设,'command: agent-preset/selected')

    def 会话面(自身)->会话存储:
        '取会话服务'
        会话=自身.ctx.获取服务('sessions')
        if 会话 is None:
            raise 命令错误('ui-commands: sessions service unavailable')
        return 会话

    def register(自身,贡献:dict)->可调用:
        '登记一条客户端命令。重名抛出'
        名=贡献['name']
        def 挂()->可调用:
            '写进贡献表，拆除时摘掉'
            if 名 in 自身.贡献:
                raise 命令错误('ui-commands: duplicate contribution for /'+名)
            自身.贡献[名]=贡献
            def 摘():
                '摘掉这条贡献'
                自身.贡献.pop(名,None)
            return 摘
        拆=自身.ctx.副作用(挂,'command.register()')
        def 拆贡献():
            '拆掉这次登记'
            拆()
        return 拆贡献

    def decorate(自身,装饰:dict)->可调用:
        '给一条宿主命令挂上裸调用界面。重名抛出'
        名=装饰['name']
        def 挂()->可调用:
            '写进装饰表，拆除时摘掉'
            if 名 in 自身.装饰:
                raise 命令错误('ui-commands: duplicate decoration for /'+名)
            自身.装饰[名]=装饰
            def 摘():
                '摘掉这条装饰'
                自身.装饰.pop(名,None)
            return 摘
        拆=自身.ctx.副作用(挂,'command.decorate()')
        def 拆装饰():
            '拆掉这次装饰'
            拆()
        return 拆装饰

    def dismiss(自身,命令名:str):
        '关掉这个命令已经打开的弹出，草稿留着，焦点还给编写器'
        for 弹出 in 自身.弹出.values:
            if 弹出.存储.读快照()['command']==命令名:
                弹出.dismiss({'focusComposer':True})

    def popupFor(自身,作用域:上下文)->弹出选定控制器:
        '这场会话的弹出控制器。作用域必须还指着保留中的那一代'
        会话面=自身.会话面()
        会话=会话面.sessionOf(作用域)
        绑定=None if 会话 is None else 会话面.binding(会话.sessionId)
        if 绑定 is None or 绑定.session is not 会话:
            raise 命令错误('command.popupFor requires a retained Session scope')
        键=绑定.ctx
        已有=自身.弹出.get(键)
        if 已有 is not None:
            return 已有
        def 消费(片段:dict)->bool:
            '选中成功后消费打开时的令牌'
            if 片段['via']=='menu':
                守卫={'kind':'span','span':片段['span']}
            else:
                守卫={'kind':'bare-token','token':片段['token']}
            return 键.首个结果(键,'slash/input-consume-token',{'guard':守卫}) is True
        def 聚焦():
            '把焦点还给这场会话的编写器'
            对话=键.获取服务('conversation')
            if 对话 is None:
                return
            对话.input.按作用域取门面(键).focus()
        控制器=弹出选定控制器({'consume':消费,'focusComposer':聚焦,'ctx':键})
        自身.弹出.set(键,控制器)
        def 拆会话()->可调用:
            '会话作用域拆除时丢掉控制器'
            def 清():
                '取消在途弹出并从弱表摘掉'
                控制器.dispose()
                自身.弹出.delete(键)
            return 清
        键.副作用(拆会话,'command: session popup')
        return 控制器

    def 候选(自身,会话:object,请求:dict)->list:
        '宿主目录加上还能用的贡献。空查询按添加、指令分区'
        表=自身.目录.确保就绪(会话标识(会话),请求['signal'])
        行=[]
        已见=set()
        for 项 in 表:
            已见.add(项.名称)
            行项={'name':项.名称}
            方名=第一方命令名(项)
            面=None if 方名 is None else 宿主面.get(方名)
            if 面 is None:
                行项['description']=项.说明
            else:
                行项['label']=面['label']
                行项['description']=面['description']
                if 面['icon'] is not None:
                    行项['icon']=面['icon']
            if 项.输入 is not None:
                行项['hint']=项.输入.提示
            行.append(行项)
        for 贡献 in 自身.贡献.values():
            if not 贡献['available'](会话):
                continue
            if 贡献['name'] in 已见:
                raise 命令错误('ui-commands: contribution /'+贡献['name']+' collides with a host command')
            行项={'name':贡献['name']}
            if 贡献.get('label') is not None:
                行项['label']=贡献['label']()
            if 贡献.get('description') is not None:
                行项['description']=贡献['description']()
            if 贡献.get('icon') is not None:
                行项['icon']=贡献['icon']
            行.append(行项)
        #空查询按添加、指令两个分区排。有查询词就按名字排序后直接返回
        可见=[]
        for 项 in 行:
            提示=项.get('hint')
            if 请求['position']=='leading' or 提示 is None:
                可见.append(项)
        if 请求['query']!='':
            return 名次匹配.按名排序(可见,请求['query'])
        已列=set(分区行名['add'])|set(分区行名['commands'])
        按名={}
        for 项 in 可见:
            按名[项['name']]=项
        def 挑出(名表:tuple|list)->list:
            '按分区名单挑出仍可见的行'
            选出=[]
            for 名 in 名表:
                if 名 in 按名:
                    选出.append(按名[名])
            return 选出
        添加=[]
        for 项 in 挑出(分区行名['add']):
            拷=dict(项)
            拷['section']='添加'
            添加.append(拷)
        指令=[]
        for 项 in 挑出(分区行名['commands']):
            拷=dict(项)
            拷['section']='指令'
            指令.append(拷)
        for 项 in 可见:
            if 项['name'] not in 已列:
                拷=dict(项)
                拷['section']='指令'
                指令.append(拷)
        return 添加+指令

    def 派发(自身,点选:dict)->str|dict|None:
        '菜单点选：贡献或装饰走弹出或动作，宿主带参数的认领，裸宿主命令直接执行'
        名=点选['candidate']['name']
        会话=点选['session']
        片段={'via':'menu','span':点选['span']}
        贡献=自身.贡献.get(名)
        if 贡献 is not None and 贡献['available'](会话):
            自身.调用(名,贡献['ui'],会话,片段)
            return 'handled'
        描=自身.目录.解析(会话标识(会话),名)
        if 描 is None:
            return None
        装饰=自身.装饰.get(名)
        if 装饰 is not None and 装饰['available'](会话):
            自身.调用(名,装饰['ui'],会话,片段)
            return 'handled'
        if 描.get('input') is not None:
            方名=第一方命令名(描)
            展示=描.名称 if 方名 is None else 宿主面[方名]['token']
            return {'claim':自身.前缀认领(描,会话,展示)}
        自身.经片段消费(会话标识(会话),片段)
        自身.分离执行(描,会话,'/'+名)
        return 'handled'

    def 匹配空格(自身,会话:object,令牌:str)->dict|None:
        '空格只让宿主的带参数命令认领'
        认领=自身.认领于(会话,令牌)
        if 认领 is None:
            return None
        return {'claim':认领}

    def 匹配认领(自身,会话:object,令牌:str,信号:object)->dict|None:
        '目录就绪后再回答空格那一列。只解析，不执行'
        自身.目录.确保就绪(会话标识(会话),信号)
        return 自身.认领于(会话,令牌)

    def 认领于(自身,会话:object,令牌:str)->dict|None:
        '这个令牌如果是宿主的带参数命令，就交出认领'
        if 令牌.startswith('/') is False:
            return None
        键入=令牌[1:]
        if 键入 in 自身.贡献:
            return None
        描=自身.目录.解析(会话标识(会话),键入)
        if 描 is None or 描.输入 is None:
            return None
        return 自身.前缀认领(描,会话,键入)

    def 匹配回车(自身,会话:object,行:str,信号:object,信封:dict)->str|dict|None:
        '回车：贡献和装饰只认裸令牌，带参数的宿主命令认领，其余裸命令直接执行'
        修剪=行.strip()
        if 修剪.startswith('/') is False:
            return None
        空=空白下标(修剪)
        令牌=修剪 if 空==-1 else 修剪[:空]
        裸=空==-1
        键入名=令牌[1:]
        if 键入名=='':
            return None
        #附件只有动作界面，或宿主声明接受附件时才放行
        def 拒附件():
            '这条命令不收附件'
            raise 命令错误('/'+键入名+' 不接受附件，请先移除附件')
        贡献=自身.贡献.get(键入名)
        if 贡献 is not None and 贡献['available'](会话):
            if 裸 is False:
                return None
            if 信封['attachments']>0 and 贡献['ui']['kind']!='action':
                拒附件()
            自身.调用(键入名,贡献['ui'],会话,{'via':'enter','token':令牌})
            return 'handled'
        自身.目录.确保就绪(会话标识(会话),信号)
        描=自身.目录.解析(会话标识(会话),键入名)
        if 描 is None:
            return None
        名=描.名称
        规范='/'+名+修剪[len(令牌):]
        if 裸 is True:
            装饰=自身.装饰.get(名)
            if 装饰 is not None and 装饰['available'](会话):
                if 信封['attachments']>0 and 装饰['ui']['kind']!='action':
                    拒附件()
                自身.调用(名,装饰['ui'],会话,{'via':'enter','token':令牌})
                return 'handled'
        if 描.输入 is not None:
            if 信封['attachments']>0 and 描.输入.允许附件 is not True:
                拒附件()
            return {'claim':自身.前缀认领(描,会话,令牌[1:])}
        if 裸 is False:
            return None
        if 信封['attachments']>0:
            拒附件()
        自身.经片段消费(会话标识(会话),{'via':'enter','token':令牌})
        自身.分离执行(描,会话,规范)
        return 'handled'

    def 调用(自身,命令名:str,界面:dict,会话:object,片段:dict):
        '动作先消费令牌再跑。弹出则打开这场会话的壳'
        if 界面['kind']=='action':
            自身.经片段消费(会话标识(会话),片段)
            界面['run'](会话)
            return
        作用=自身.作用域于(会话标识(会话))
        if 作用 is None:
            return
        自身.popupFor(作用).open(命令名,界面,会话,片段)

    def 前缀认领(自身,描:命令描述记录,会话:object,展示:str)->dict:
        '草稿里留展示拼写。提交时换成目录名'
        令牌='/'+展示+' '
        行='/'+描.名称+' '
        认领={'name':描.名称,'token':令牌}
        输入=描.输入
        if 输入 is not None:
            认领['hint']=输入.提示
        if 输入 is not None and 输入.允许附件 is True:
            认领['attachments']=True
        def 提交(参数:str,作用域:object=None,附件:tuple=())->dict:
            '把参数拼到目录名后面再执行'
            return 自身.执行(会话,行+参数,附件)
        认领['submit']=提交
        return 认领

    def 执行(自身,会话:object,行:str,附件:tuple=())->dict:
        '向这场会话执行一行。拒绝抛出。未匹配或处理失败把草稿留在编写器'
        标识=会话标识(会话)
        智能体=自身.ctx.agents.获取(标识)
        值=自身.ctx.commands.执行(智能体,行,附件,None)
        if 值 is None:
            return {'kind':'error','text':'unknown or malformed command: '+行}
        修剪=行.strip()
        分隔=空白下标(修剪)
        段=修剪 if 分隔==-1 else 修剪[:分隔]
        自身.通知已执行(标识,段[1:],值.结果)
        if len(附件)>0 and 值.结果.种类=='error':
            return {'kind':'error','text':值.结果.文本}
        return {'kind':'success'}

    def 通知已执行(自身,会话标识值:str,名:str,结果:object):
        '发出本地回执。单个监听失败不改变这次接纳'
        参数列表=['command/executed',会话标识值,名,结果]
        事件总线=自身.ctx.事件
        解析监听=获取内部数据(事件总线,'解析监听器')
        for 监听 in 解析监听(事件总线,'emit',参数列表):
            try:
                监听(会话标识值,名,结果)
            except Exception as 错误:
                自身.警告监听失败(名,错误)

    def 警告监听失败(自身,命令名:str,错误:object):
        '记下一条 command/executed 监听失败'
        自身.ctx.日志.警告('client command: a command/executed listener for "%s" failed',命令名)
        自身.ctx.日志.警告(错误)

    def 分离执行(自身,描:命令描述记录,会话:object,行:str):
        '裸命令在后台执行。只有没进处理函数的接纳失败才提示编写器'
        try:
            结局=自身.执行(会话,行)
        except Exception as 错误:
            自身.提示(会话标识(会话),'error',str(错误))
            return
        if 结局['kind']=='error':
            if 结局.get('text') is not None:
                文=结局['text']
            else:
                文='/'+描.名称+' failed'
            自身.提示(会话标识(会话),'error',文)

    def 经片段消费(自身,标识:str,片段:dict):
        '让这场会话消费打开时的令牌'
        作用=自身.作用域于(标识)
        if 作用 is None:
            return
        if 片段['via']=='menu':
            守卫={'kind':'span','span':片段['span']}
        else:
            守卫={'kind':'bare-token','token':片段['token']}
        作用.首个结果(作用,'slash/input-consume-token',{'guard':守卫})

    def 提示(自身,标识:str,级别:str,文本:str):
        '把接纳失败送到这场会话的编写器'
        作用=自身.作用域于(标识)
        if 作用 is None:
            return
        对话=作用.获取服务('conversation')
        if 对话 is None:
            return
        对话.input.按作用域取门面(作用).notify(级别,文本)

    def 作用域于(自身,标识:str)->上下文|None:
        '会话标识换成作用域。没有则 None'
        return 自身.会话面().scope(标识)
