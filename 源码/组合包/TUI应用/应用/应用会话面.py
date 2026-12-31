'TUI 应用的会话面：列表刷新、打开、新建、置顶归档改名与各类浮层动作'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import time,uuid
from ....内核.智能体 import 模型选择工具,模型选择
from ...嵌入式 import 模型选项
from ..模型.对话视图 import 对话视图
from ..组件.左栏 import 会话行
from .采集器 import 采集环境
from .应用常量 import 会话列表间隔
from .浮层 import 确认浮层, 列表浮层, 输入浮层, 详情浮层, 帮助浮层
if 仅类型检查:
    from 依赖.cordis import 上下文

__all__=['应用会话面']

class 应用会话面:
    '会话列表与各类会话动作'
    @staticmethod
    def 空设置(智能体上下文:上下文,智能体:object):
        '恢复会话用的空 setup；agents 恢复接口要求这个回调，TUI 不装额外预设'
        return None

    def _刷新会话列表(自身):
        '每两秒从工作区注册表重读一次左栏；行缓存保持会话顺序'
        现在=time.monotonic()
        if 现在-自身._上次会话刷新<会话列表间隔 and len(自身._会话行缓存)>0:
            return
        自身._上次会话刷新=现在
        旧当前=自身.左栏游标.当前(自身._会话行缓存)
        旧号=旧当前.会话号 if 旧当前 is not None else None
        注册表=自身.服务('workspaceRegistry')
        列表=None
        if 注册表 is not None:
            try:
                列表=注册表.读列表()
            except Exception as 错误:
                if not 自身._工作区挂接告警:
                    自身._工作区挂接告警=True
                    自身.通知(f'读取工作区列表失败：{type(错误).__name__}: {错误}','错误')
        if 列表 is None:
            视图=自身.活动
            目录=str(视图.智能体.session.header.get('cwd') or '')
            当前=视图.智能体.session.id
            标题=自身.会话标题(当前)
            视图.标题=标题
            自身._会话行缓存=[会话行(当前,标题,目录 or '当前目录',
                视图.状态.状态.阶段,视图.状态.状态.未读,False,False,True)]
            自身._对齐左栏(旧号)
            return
        自身._工作区挂接告警=False
        钉=set(列表.钉住会话标识)
        档=set(列表.归档会话标识)
        标题表=自身._批量标题(列表)
        if 自身._活动号 in 标题表:
            自身.活动.标题=标题表[自身._活动号]
        当前=自身._活动号
        行列表=[]
        挂上=set()
        for 项 in 列表.条目:
            for 号 in 项.会话标识:
                挂上.add(号)
                视图=自身.视图表.get(号)
                行列表.append(会话行(号,标题表.get(号,'未命名'),项.标题,
                    视图.状态.状态.阶段 if 视图 is not None else '空闲',
                    bool(视图 is not None and 视图.状态.状态.未读),
                    号 in 钉,号 in 档,号==当前))
        if 当前 not in 挂上:
            视图=自身.活动
            目录=str(视图.智能体.session.header.get('cwd') or '')
            if 目录!='':
                try:
                    实体=注册表.按路径解析(目录)
                    if 实体 is None:
                        实体=注册表.创建(目录)
                    实体.挂接会话(当前)
                    自身._工作区挂接告警=False
                    自身._上次会话刷新=0.0
                except Exception as 错误:
                    if not 自身._工作区挂接告警:
                        自身._工作区挂接告警=True
                        自身.通知(f'挂接工作区失败：{type(错误).__name__}: {错误}','警告')
            行列表.insert(0,会话行(当前,视图.标题,目录 or '当前目录',
                视图.状态.状态.阶段,视图.状态.状态.未读,False,False,True))
        自身._会话行缓存=行列表
        自身._对齐左栏(旧号)

    def _批量标题(自身,列表:object)->dict:
        '给左栏每个会话重新取标题并刷新缓存'
        标号表={}
        号列表=[]
        for 项 in 列表.条目:
            for 号 in 项.会话标识:
                号列表.append(号)
        查询=自身.服务('sessionQuery')
        if 查询 is None or len(号列表)==0:
            return 标号表
        for 号,项 in zip(号列表,查询.批量读取标题快照(号列表)):
            if type(项).__name__=='投影拒绝':
                标号表[号]=自身._标题缓存.get(号,'未命名')
                continue
            观察=项.投影值
            if 观察.标题 is not None:
                标号表[号]=观察.标题.标题
                自身._标题缓存[号]=标号表[号]
            else:
                标号表[号]=自身.会话标题(号)
                if 标号表[号]!='未命名':
                    自身._标题缓存[号]=标号表[号]
        return 标号表

    def 打开会话(自身,行:会话行):
        '已有视图就切；活会话直接采用；都不是就按持久会话恢复'
        # 视图表里已有就只切活动号
        if 行.会话号 in 自身.视图表:
            自身._切活动(行.会话号)
            return
        # 注册表里还活着就采用并回灌
        智能体注册=自身.服务('agents')
        在线智能体=智能体注册.获取(行.会话号) if 智能体注册 is not None else None
        if 在线智能体 is not None:
            视图=对话视图(在线智能体,自身.会话标题(行.会话号),自身.密度)
            自身.视图表[行.会话号]=视图
            模型选择工具.选择持有(在线智能体)
            自身._切活动(行.会话号)
            自身._回灌(视图)
            自身._上次会话刷新=0.0
            return
        # 否则按持久会话恢复；cwd 由持久化头给出，不再先经会话查询预检
        if 智能体注册 is None:
            自身.通知('这棵树没有 agents 服务','错误')
            return
        try:
            句柄=智能体注册.恢复({
                'resumeSessionId':行.会话号,
                'agentOptions':自身._模型选项(),
                'setup':应用会话面.空设置,
            })
        except Exception as 错误:
            自身.通知(f'恢复会话失败：{type(错误).__name__}: {错误}','错误')
            return
        视图=对话视图(句柄.智能体,自身.会话标题(行.会话号),自身.密度)
        自身.视图表[行.会话号]=视图
        模型选择工具.选择持有(句柄.智能体)
        自身._切活动(行.会话号)
        自身._回灌(视图)
        自身._上次会话刷新=0.0

    def 新建会话(自身):
        '按默认模型选项开一个新会话'
        服务=自身.服务('agents')
        if 服务 is None:
            自身.通知('这棵树没有 agents 服务','错误')
            return
        会话号='session-'+uuid.uuid4().hex
        try:
            句柄=服务.创建({
                'sessionId':会话号,
                'meta':{'cwd':自身.活动.智能体.session.header.get('cwd')},
                'agentOptions':自身._模型选项(),
            })
        except Exception as 错误:
            自身.通知(f'新建会话失败：{type(错误).__name__}: {错误}','错误')
            return
        智能体=句柄.智能体
        视图=对话视图(智能体,自身.会话标题(会话号),自身.密度)
        自身.视图表[会话号]=视图
        模型选择工具.选择持有(智能体)
        自身._切活动(会话号)
        自身._回灌(视图)
        自身._上次会话刷新=0.0
        自身.通知('已开新会话','成功')

    def 置顶会话(自身,行:会话行):
        '钉住或取消钉住'
        注册表=自身.服务('workspaceRegistry')
        if 注册表 is None:
            return
        try:
            if 行.置顶:
                注册表.取消钉住会话(行.会话号)
            else:
                注册表.钉住会话(行.会话号)
        except Exception as 错误:
            自身.通知(f'置顶会话失败：{type(错误).__name__}: {错误}','错误')
            return
        自身._上次会话刷新=0.0

    def 归档会话(自身,行:会话行):
        '归档或取消归档'
        注册表=自身.服务('workspaceRegistry')
        if 注册表 is None:
            return
        try:
            if 行.归档:
                注册表.取消归档会话(行.会话号)
            else:
                注册表.归档会话(行.会话号)
        except Exception as 错误:
            自身.通知(f'归档会话失败：{type(错误).__name__}: {错误}','错误')
            return
        自身._上次会话刷新=0.0

    def 改会话名(自身,行:会话行):
        '只给活会话改名；持久会话要先打开'
        视图=自身.视图表.get(行.会话号)
        if 视图 is None:
            自身.通知('先打开这个会话再改名','警告')
            return

        def 落(文本:str):
            '通过标题服务写用户标题'
            新=文本.strip()
            if 新=='':
                return
            服务=自身.服务('sessionTitle')
            if 服务 is None:
                自身.通知('没有 sessionTitle 服务，无法改名','错误')
                return
            try:
                结果=服务.重命名(视图.智能体.session,新)
            except Exception as 错误:
                自身.通知(f'改名失败：{type(错误).__name__}: {错误}','错误')
                return
            标题=str(结果.get('title') or 新)
            自身._标题缓存[行.会话号]=标题
            视图.标题=标题
            自身._上次会话刷新=0.0

        自身.浮层.推入(输入浮层('改名','改会话名','标题',行.标题,落))

    def _定位左栏(自身,会话号:str|None)->bool:
        '把左栏游标放到指定会话的可见行上；找不到不动并交回 False'
        if 会话号 is None:
            return False
        可见=自身.左栏游标.可见(自身._会话行缓存)
        for 位置,序 in enumerate(可见):
            if 自身._会话行缓存[序].会话号==会话号:
                自身.左栏游标.选中=位置
                return True
        return False

    def _对齐左栏(自身,旧号:str|None):
        '行缓存重排后保住游标：待对齐时跟活动会话，否则跟原来那行'
        目标=自身._活动号 if 自身._左栏待对齐 else 旧号
        if 目标 is not None and 自身._定位左栏(目标):
            自身._左栏待对齐=False
            return
        自身.左栏游标.夹住(自身._会话行缓存)

    def _切活动(自身,会话号:str):
        '切当前会话并复位；左栏游标跟到新会话'
        自身._活动号=会话号
        自身._左栏待对齐=not 自身._定位左栏(会话号)
        自身._拖选中=False
        自身.视图表[会话号].状态.已读()
        自身.焦点='撰写器'
        自身._上次会话刷新=0.0
        自身.脏=True

    def _模型选项(自身)->dict:
        '默认模型选择，按 provider、model 交给 agents'
        模型=自身.服务('agentDefaultModel')
        if 模型 is None:
            return 模型选项().成字典()
        选=模型.当前选择()
        return 模型选项(选.提供方,选.模型).成字典()

    def 发命令给服务(自身,行:str)->bool:
        '转给 commands 服务；认不出就报错'
        if 自身.命令服务 is None:
            自身.通知('这棵树没有 commands 服务','错误')
            return True
        回执=None
        try:
            回执=自身.命令服务.执行(自身.活动.智能体,行,(),None)
        except Exception as 错误:
            自身.通知(f'命令执行失败：{type(错误).__name__}: {错误}','错误')
            return True
        if 回执 is None:
            自身.通知('没有这条命令：'+行,'警告')
            return True
        内容=回执.结果.转字典()
        自身.通知(str(内容.get('text') or ('完成' if 内容.get('kind')=='success' else '命令失败')),
            '成功' if 内容.get('kind')=='success' else '错误')
        return True

    def 请求退出(自身):
        '先确认再退出'

        def 落(确认:bool):
            '确认才退出'
            if 确认:
                自身.要退出=True

        自身.浮层.推入(确认浮层('退出','退出后终端会恢复，会话保留。',落,'退出','留下'))

    def 重启(自身):
        '退出主循环，由启动层重新执行 TUI 并恢复当前会话'
        自身.要重启=True
        自身.要退出=True

    def 打开帮助(自身):
        'F1'
        自身.浮层.推入(帮助浮层())

    def 打开恢复(自身):
        '列出持久会话供恢复'
        查询=自身.服务('sessionQuery')
        if 查询 is None:
            自身.通知('没有 sessionQuery 服务','错误')
            return
        try:
            会话列表=查询.列出会话()
            标识列表=[项.会话头['id'] for 项 in 会话列表]
            快照表=查询.批量读取标题快照(标识列表) if len(标识列表)>0 else []
        except Exception as 错误:
            自身.通知(f'列出会话失败：{type(错误).__name__}: {错误}','错误')
            return
        项目=[]
        号表={}
        for 序号,项 in enumerate(会话列表):
            头=项.会话头
            标识=头['id']
            快照=快照表[序号]
            if type(快照).__name__!='投影拒绝' and 快照.投影值.标题 is not None:
                结果=str(快照.投影值.标题.标题)
                自身._标题缓存[标识]=结果
            elif type(快照).__name__!='投影拒绝':
                结果=str(自身.会话标题(标识))
            else:
                结果=自身._标题缓存.get(标识,'未命名')
            目录=str(头['cwd'] if 'cwd' in 头 and 头['cwd'] is not None else '')
            项目.append((结果,目录))
            号表[(结果,目录)]=标识
        if len(项目)==0:
            自身.通知('没有可恢复的会话','信息')
            return

        def 选中(项:tuple):
            '按标签与目录找回会话号'
            号=号表.get((项[0],项[1]))
            if 号 is not None:
                自身.打开会话(会话行(号,项[0],项[1],'空闲',False,False,False,False))

        自身.浮层.推入(列表浮层('恢复','恢复会话',项目,选中,'回车恢复 · Esc 关闭'))

    def 切换模型(自身,参数:str):
        '空参数给提示；provider/model 直接切'
        if 参数.strip()=='':
            模型=自身.服务('agentDefaultModel')
            当前='未知'
            if 模型 is not None:
                选=模型.当前选择()
                当前=f'{选.提供方}/{选.模型}'
            自身.通知('当前模型 '+当前+'；用法 /model provider/model','信息')
            return
        片=参数.strip().split('/',1)
        if len(片)!=2 or 片[0]=='' or 片[1]=='':
            自身.通知('模型要写成 provider/model','警告')
            return
        服务=自身.服务('llm')
        if 服务 is None:
            自身.通知('没有 llm 服务，无法切换模型','错误')
            return
        try:
            解析=服务.解析调用配置({'provider':片[0],'model':片[1]})
            力度=解析['reasoningEffort'] if 'reasoningEffort' in 解析 and 解析['reasoningEffort'] is not None else None
            选中=模型选择(解析['provider'],解析['model'],力度)
            智能体=自身.活动.智能体
            智能体.session.追加('model/selection',选中.转字典())
            模型选择工具.选择持有(智能体).设(选中)
        except Exception as 错误:
            自身.通知(f'切换模型失败：{type(错误).__name__}: {错误}','错误')
            return
        自身.通知('模型切到 '+参数.strip(),'成功')

    def 切换计划(自身):
        '翻转计划模式'
        服务=自身.服务('planMode')
        if 服务 is None:
            自身.通知('没有 planMode 服务','错误')
            return
        try:
            结局=服务.选择计划模式(自身.活动.智能体,
                not 服务.获取计划状态(自身.活动.智能体).激活)
        except Exception as 错误:
            自身.通知(f'切换计划模式失败：{type(错误).__name__}: {错误}','错误')
            return
        自身.采集.刷新(采集环境(自身),True)
        自身.通知('计划模式：'+自身.结局名(结局),'信息')

    def 设计划模式(自身,开:bool):
        '直接设定计划模式'
        服务=自身.服务('planMode')
        if 服务 is None:
            自身.通知('没有 planMode 服务','错误')
            return
        try:
            结局=服务.选择计划模式(自身.活动.智能体,开)
        except Exception as 错误:
            自身.通知(f'设置计划模式失败：{type(错误).__name__}: {错误}','错误')
            return
        自身.采集.刷新(采集环境(自身),True)
        自身.通知('计划模式：'+自身.结局名(结局),'信息')

    @staticmethod
    def 结局名(结局:object)->str:
        '计划模式切换的结局说法'
        return {'committed':'已切换','queued':'下一步生效',
            'cancelled':'已取消','noop':'没有变化'}.get(结局,str(结局))

    def 清空转录(自身):
        '只清界面，不动日志'
        视图=自身.活动
        视图.转录.清空()
        视图.表.清理([])
        视图.视口.到顶(视图.表,视图.转录.块列表)
        视图.上次总高=0
        自身.通知('界面转录已清空，日志未动','信息')

    def 打开状态(自身):
        '一份只读详情'
        视图=自身.活动
        文案=视图.状态.文案(time.monotonic())
        自身.浮层.推入(详情浮层('会话状态',[
            ('会话',视图.标题),
            ('会话号',视图.智能体.session.id),
            ('事件数',str(len(视图.转录.事件列表))),
            ('用量',视图.转录.用量文本() or '未知'),
            ('阶段',文案.阶段+((' · '+文案.细节) if 文案.细节 else '')),
            ('待批',str(视图.状态.状态.待批)),
            ('待答',str(视图.状态.状态.待答)),
            ('颜色',自身.色彩.描述()),
            ('密度','紧凑' if 自身.密度.紧凑 else '舒适'),
        ]))

    def 展开详情(自身,调用号:str):
        '按调用号展开工具块'
        块=自身.活动.转录.找工具块(调用号)
        if 块 is None:
            自身.通知('找不到调用 '+调用号,'警告')
            return
        块.切换展开()
        自身.脏=True

    def 切换密度(自身,参数:str=''):
        '舒适/紧凑；空参数就是翻转'
        紧=自身.密度.紧凑
        if 参数=='紧凑':
            紧=True
        elif 参数=='舒适':
            紧=False
        else:
            紧=not 紧
        自身.密度=自身.密度.改紧凑(紧)
        自身.通知('密度：'+('紧凑' if 紧 else '舒适'),'信息')

    def 切换推理(自身):
        '显示或隐藏推理'
        显示=not 自身.密度.显示推理
        自身.密度=自身.密度.改显示推理(显示)
        自身.通知('推理显示：'+('开' if 显示 else '关'),'信息')

    def 打开历史(自身):
        '输入历史，选中即填回撰写器'
        历史=自身.活动.输入框.历史
        if len(历史)==0:
            自身.通知('还没有输入历史','信息')
            return

        def 选中(项:tuple):
            '按前缀找回原文'
            for 文本 in reversed(历史):
                if 文本.replace('\n',' ')[:60]==项[0]:
                    自身.活动.输入框.设文本(文本)
                    return

        自身.浮层.推入(列表浮层('历史','输入历史',
            [(文本.replace('\n',' ')[:60],'') for 文本 in reversed(历史)],
            选中,'回车填回撰写器'))

    def _动作列表(自身)->list:
        '命令面板的全部动作'
        return [
            ('发送消息','Enter',自身.发送),
            ('新建会话','n',自身.新建会话),
            ('恢复会话','/resume',自身.打开恢复),
            ('切换计划模式','/plan',自身.切换计划),
            ('切换推理显示','/reasoning',自身.切换推理),
            ('切换密度','/density',自身.切换密度),
            ('清空界面转录','/clear',自身.清空转录),
            ('查看会话状态','/status',自身.打开状态),
            ('输入历史','/history',自身.打开历史),
            ('键位帮助','F1',自身.打开帮助),
            ('开关左栏','Ctrl+B',自身._开关左栏),
            ('开关右栏','Ctrl+J',自身._开关右栏),
            ('焦到撰写器','Alt+2',自身._焦点输入),
            ('焦到转录','Tab',自身._焦点转录),
            ('退出','Ctrl+Q',自身.请求退出),
        ]

    def _开关左栏(自身):
        '开关左栏；收起时焦点退回撰写器'
        自身.左开=not 自身.左开
        if not 自身.左开 and 自身.焦点=='左栏':
            自身.焦点='撰写器'

    def _开关右栏(自身):
        '开关右栏；收起时焦点退回撰写器'
        自身.右开=not 自身.右开
        if not 自身.右开 and 自身.焦点=='右栏':
            自身.焦点='撰写器'

    def _焦点输入(自身):
        '焦点到撰写器'
        自身.焦点='撰写器'

    def _焦点转录(自身):
        '焦点到转录'
        自身.焦点='转录'

