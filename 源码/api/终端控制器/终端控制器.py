'会话拥有的用户终端，权限与执行环境的系统用户相同。拥有者是一个会话上的终端账；分配是创建失败后仍占名额的残留'
from __future__ import annotations
lazy import re
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from queue import Queue as 队列
lazy from threading import Event as 事件
lazy from ...依赖.工具 import 聚合错误
lazy from ...依赖.cordis import 服务
lazy from .配置模式 import 终端控制器配置#部署限额与可选壳剖面
lazy from .命令解释器 import 发现命令解释器,命令解释器工具
lazy from .浏览器终端 import 浏览器终端
lazy from .保持 import 终端保持
lazy from .异常 import 终端上限错误,终端不可用
lazy from ...子进程.子进程 import 终端启动规格,进程环境
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['终端控制器插件','终端附着']#视图在界面包

身份形态=re.compile(r'^[\w-]{1,128}\Z',re.ASCII)#1 到 128 位的字母、数字、下划线或连字符


class 终端附着:
    '本进程的一次终端输入通道。命令进队列，帧由 帧() 交出'
    def __init__(自身,终端:浏览器终端,配置值:dict):
        '记下终端与限额，序号从零起'
        自身._终端=终端
        自身._配置值=配置值
        自身._序号=0
        自身._队列=队列()

    def _命令流(自身):
        '把队列里的命令逐条交出，None 表示结束'
        while True:
            命令=自身._队列.get()
            if 命令 is None:
                return
            yield 命令

    def 帧(自身):
        '先交屏幕基线，再跟输出与状态帧'
        yield from 自身._终端.附着(自身._命令流(),自身._配置值,None)

    def 写入(自身,数据:str):
        '排队一段键盘输入'
        自身._序号+=1#序号先加，队列里的序号就是这一条
        自身._队列.put({'type':'write','data':数据,'sequence':自身._序号})

    def 改尺寸(自身,列数:int,行数:int):
        '排队一次尺寸变更'
        自身._序号+=1
        自身._队列.put({'type':'resize','cols':列数,'rows':行数,'sequence':自身._序号})

    def 结束(自身):
        '让命令流结束。重复调用无事'
        自身._队列.put(None)


class 终端控制器插件(服务):
    '类型化远程控制短暂的、属于会话的终端进程'
    依赖=['subprocess','sandboxPolicy','workingDirectory']
    Config=终端控制器配置#框架槽

    def __init__(自身,上下文:上下文,配置值:终端控制器配置):
        '挂上进程拆除'
        super().__init__(上下文,'terminalController')
        自身.配置值=配置值.转策略()
        自身.拥有者={}

        def 拆除效果()->可调用:
            '拆掉全部会话拥有者'

            def 清理():
                '聚合清理失败'
                失败=[]
                for 标识,拥有 in list(自身.拥有者.items()):
                    try:#一路失败不挡住其余
                        自身._拆除拥有者(标识,拥有)
                    except BaseException as 错误:
                        失败.append(错误)
                if len(失败)>0:
                    raise 聚合错误(失败,'浏览器终端清理失败')

            return 清理

        上下文.副作用(拆除效果,'terminal-controller.processes')

    def 读环境(自身,agent:object,signal:object)->dict:
        '读取会话当前目录和终端限额。不访问文件系统，也不查壳'
        执行=自身._获取执行环境(agent)
        工作目录=执行['workingDirectory']
        return {#已记录的目录和限额。保留中的终端仍用自己的进程目录
            'cwd':工作目录.取当前目录(agent.session),
            'maxInputBytes':自身.配置值['maxInputBytes'],
            'maxBufferedBytes':自身.配置值['maxBufferedBytes'],
            'maxCols':自身.配置值['maxCols'],
            'maxRows':自身.配置值['maxRows'],
            'scrollback':自身.配置值['scrollback'],
        }

    def 列出壳(自身,agent:object,signal:object)->list:
        '在会话的执行环境里发现已安装的壳。配置或系统默认在前'
        执行=自身._获取执行环境(agent)
        return 发现命令解释器(执行['subprocess'],自身.配置值['shell'],自身.配置值['shellCandidates'],None)

    def 列出终端(自身,sessionId:str)->list:
        '列出保留的终端。不解析、也不激活智能体'
        拥有=自身.拥有者.get(sessionId)
        if 拥有 is None:
            return []
        结果=[]
        for 终端 in 拥有['terminals'].values():
            结果.append(终端.info)
        for 分配 in 拥有['allocations'].values():
            结果.append(分配['info'])
        return 结果

    def 创建终端(自身,agent:object,request:dict,signal:object)->dict:
        '按调用方给出的身份分配一次用户壳。已提交的终端在断线后仍在'
        标识=request['id']
        if 身份形态.match(标识) is None:
            raise RuntimeError('Invalid terminal identity')
        自身._校验尺寸(request['cols'],request['rows'])
        拥有=自身._获取或建立拥有者(agent)
        自身._要求开着(拥有,标识)

        #已提交的直接交还。同一次分配还在进行就等它
        已提交终端=拥有['terminals'].get(标识)
        if 已提交终端 is not None:
            return 已提交终端.info
        进行=拥有['pending'].get(标识)
        if 进行 is not None:
            进行.wait()
            if 进行.错误 is not None:
                raise 进行.错误
            自身._要求开着(拥有,标识)
            return 进行.值.info

        #名额把已提交、进行中和失败残留算在一起
        占用=set(list(拥有['terminals'])+list(拥有['pending'])+list(拥有['allocations']))
        if len(占用)>=自身.配置值['maxTerminals']:
            raise 终端上限错误(自身.配置值['maxTerminals'])
        完成=事件()
        完成.错误=None
        完成.值=None
        拥有['pending'][标识]=完成

        #分配成功才提交，并摘掉失败残留
        try:
            终端=自身._生成(agent,拥有,request,None)
            拥有['terminals'][标识]=终端
            拥有['allocations'].pop(标识,None)

            def 关闭中():
                '终止前先关上身份'
                拥有['closedIds'].add(标识)

            def 摘掉终端():
                '成功终止后摘掉这一条'
                拥有['terminals'].pop(标识,None)

            def 失败时(错误:object):
                '后台清理失败只记日志'
                自身.ctx.日志.错误('浏览器终端清理失败',错误)

            终端.监视(自身.配置值,关闭中,摘掉终端,失败时)
            自身._要求开着(拥有,标识)#监视前被关闭则拒绝，进程仍留下
            完成.值=终端
            return 终端.info
        except BaseException as 错误:#等的人要看见同一次失败
            完成.错误=错误
            raise
        finally:#成功或失败都放开等待，并摘掉进行中
            完成.set()
            拥有['pending'].pop(标识,None)

    def 保持终端(自身,sessionId:str,id:str,signal:object):
        '为窗口保持已有终端。不激活智能体，也不拿输入控制'
        拥有=自身.拥有者.get(sessionId)#可以是未激活的已保存布局
        终端=None if 拥有 is None else 拥有['terminals'].get(id)
        已关=拥有 is not None and id in 拥有['closedIds']
        if 终端 is None or 已关:
            raise 终端不可用('终端正在关闭或不可用')
        yield from 终端.保持进程()#交出 retained 后这一路结束

    def 附着终端(自身,agent:object,id:str)->终端附着:
        '本进程的一次输入通道。输出由 帧() 交，输入走队列'
        return 终端附着(自身._获取终端(agent,id),自身.配置值)

    def 改标题(自身,agent:object,id:str,title:str):
        '改显示名，不改壳'
        if len(title.strip())==0 or len(title)>120:
            raise RuntimeError('终端标题必须是 1 到 120 个字符')
        自身._获取终端(agent,id).重命名(title.strip())

    def 关闭终端(自身,agent:object,id:str):
        '关闭身份并杀掉进程范围。重复关闭成功。清理失败则留下以便重试'
        拥有=自身._获取或建立拥有者(agent)
        拥有['closedIds'].add(id)
        进行=拥有['pending'].get(id)
        if 进行 is not None:#创建可能已经占了进程，先等它落定
            进行.wait()
        终端=拥有['terminals'].get(id)
        if 终端 is not None:
            终端.关闭()
            拥有['terminals'].pop(id,None)
            return
        分配=拥有['allocations'].get(id)
        if 分配 is None:
            return
        分配['cleanup'].关闭()
        拥有['allocations'].pop(id,None)

    def _获取或建立拥有者(自身,agent:object)->dict:
        '没有则创建，并挂上智能体拆除'
        标识=agent.id
        拥有=自身.拥有者.get(标识)
        if 拥有 is not None:
            return 拥有
        拥有={#已提交、进行中、失败残留、已关身份，以及正在进行的拆除
            'terminals':{},
            'pending':{},
            'allocations':{},
            'closedIds':set(),
            'cleanup':None,
        }
        自身.拥有者[标识]=拥有

        def 拆除效果()->可调用:
            '拆这一个拥有者'

            def 清理():
                '委托拆除'
                自身._拆除拥有者(标识,拥有)

            return 清理

        agent.ctx.副作用(拆除效果,'terminal-controller.owner')#智能体拆除时拆终端
        return 拥有

    def _拆除拥有者(自身,标识:str,拥有:dict):
        '等进行中的创建，关终端，拆残留。失败则清掉任务以便再试'
        #已经有人在拆就加入那一次
        进行中的拆除=拥有['cleanup']
        if 进行中的拆除 is not None:
            进行中的拆除.wait()
            if 进行中的拆除.错误 is not None:
                raise 进行中的拆除.错误
            return
        完成=事件()
        完成.错误=None
        拥有['cleanup']=完成

        #创建不论成败都先等完，再关已提交的终端和残留
        try:
            for 任务 in list(拥有['pending'].values()):
                任务.wait()
            失败=[]
            for 终端 in list(拥有['terminals'].values()):
                try:
                    终端.释放()
                except BaseException as 错误:
                    失败.append(错误)
            for 分配 in list(拥有['allocations'].values()):
                try:
                    分配['cleanup'].释放()
                except BaseException as 错误:
                    失败.append(错误)
            if len(失败)>0:
                raise 聚合错误(失败,'会话终端清理失败')
            拥有['terminals'].clear()
            拥有['allocations'].clear()
            自身.拥有者.pop(标识,None)
        except BaseException as 错误:#先放开等的人，再把这次失败交出去
            完成.错误=错误
            拥有['cleanup']=None
            完成.set()
            raise
        完成.set()#成功时放开等的人

    def _获取终端(自身,agent:object,id:str)->浏览器终端:
        '获取已提交的终端。不存在或已关闭则拒绝'
        拥有=自身.拥有者.get(agent.id)
        终端=None if 拥有 is None else 拥有['terminals'].get(id)
        if 终端 is None:
            raise 终端不可用('此会话中该终端已不存在')
        自身._要求开着(拥有,id)
        return 终端

    def _要求开着(自身,拥有:dict,标识:str):
        '这个身份已经关闭则拒绝'
        if 标识 in 拥有['closedIds']:
            raise 终端不可用('此会话中该终端已关闭')

    def _校验尺寸(自身,列数:object,行数:object):
        '列和行必须是限额内的正整数'
        if (isinstance(列数,bool) or not isinstance(列数,int) or 列数<2 or 列数>自身.配置值['maxCols']
                or isinstance(行数,bool) or not isinstance(行数,int) or 行数<1 or 行数>自身.配置值['maxRows']):
            raise RuntimeError('终端尺寸超过配置上限')

    def _获取执行环境(自身,agent:object)->dict:
        '智能体上下文选择执行提供方，不注入消费服务'
        子进程=agent.ctx.获取服务('subprocess')
        沙箱政策=agent.ctx.获取服务('sandboxPolicy')
        if 子进程 is None or 沙箱政策 is None:
            raise RuntimeError('会话执行环境需要子进程和沙箱策略提供方')
        工作目录=agent.ctx.获取服务('workingDirectory')
        if 工作目录 is None:
            raise RuntimeError('会话执行环境需要工作目录提供方')
        return {'subprocess':子进程,'sandboxPolicy':沙箱政策,'workingDirectory':工作目录}

    def _生成(自身,agent:object,拥有:dict,request:dict,signal:object)->浏览器终端:
        '拉起终端。提交前失败则用保持清理，并可能留下占名额的分配'
        执行=自身._获取执行环境(agent)
        目录=执行['workingDirectory'].确保目录(agent)#目录必须还在，不能只用记录值

        #没指定路径就用配置或环境默认。指定了必须再对一次发现结果
        if 'shellPath' not in request:
            壳=命令解释器工具.解析命令解释器(执行['subprocess'],自身.配置值['shell'],None)
        else:
            壳=None
            for 发现壳 in 自身.列出壳(agent,None):
                if 发现壳['path']==request['shellPath']:
                    壳=发现壳
                    break
        if 壳 is None:
            raise RuntimeError('所选 shell 在此执行环境中不可用')

        #signal 空着，取消不进这个进程
        句柄=执行['subprocess'].启动终端(终端启动规格(
            tuple([壳['path'],*壳['args']]),
            目录,
            request['rows'],
            request['cols'],
            'xterm-256color',
            自身.配置值['disposeGraceMs'],
            进程环境((('DSH_SESSION_ID',agent.id),)),
            True,
        ))
        信息={
            'id':request['id'],
            'shell':壳,
            'title':壳['name'],
            'cwd':目录,
            'cols':request['cols'],
            'rows':request['rows'],
            'state':'running',
            'exitCode':None,#还没退出，所以没有码
        }
        try:
            return 浏览器终端(句柄,信息,自身.配置值['scrollback'],自身.配置值['maxBufferedBytes'])
        except BaseException as 错误:

            #浏览器终端没建成。这次分配仍占着名额
            def 终止():
                '关上身份、等进程自己结束并摘掉分配'
                拥有['closedIds'].add(request['id'])
                句柄.完成.wait()
                拥有['allocations'].pop(request['id'],None)

            def 失败时(清理错误:object):
                '自动清理失败只记日志'
                自身.ctx.日志.错误('浏览器终端分配清理失败',清理错误)

            清理=终端保持(自身.配置值,句柄.检查活动,终止,失败时)
            说明=str(错误)
            拥有['allocations'][request['id']]={
                'info':{**信息,'state':'failed','error':说明},
                'cleanup':清理,
            }
            try:
                清理.关闭()
            except BaseException as 清理错误:
                raise 聚合错误([错误,清理错误],'终端分配清理失败')
            raise 错误#清理完了，创建失败仍要交出去


default=终端控制器插件
