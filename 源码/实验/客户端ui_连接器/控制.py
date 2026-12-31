'''连接器界面的数据层：读官方连接器状态与运行状态、读写 mcp 服务器表、扫描两台工具已有的配置。

界面只读这里的一份快照；写入全在这一层，写完广播一次，界面自己重读。
慢活（装包、读配置文件、写回配置档）都不在渲染栈上做。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ...工具.主目录路径 import 主目录路径工具
lazy from ...工具.启动环境 import 启动环境工具,来源_进程
lazy from ...工具.线程调度 import 线程调度器
lazy from ...客户端.ui_入口 import 客户端版本
lazy from .异常 import 连接器界面错误
lazy from .目录 import 官方连接器清单
lazy from .表单 import 表单工具,服务器草稿
lazy from .导入 import 适配器表,表达式模式
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .表单 import 服务器草稿

__all__=['连接器变了','连接器控制','管理器模块名','可识传输','服务器条目']

连接器变了='ui-connectors/changed'#快照换了一份，界面醒来重读
管理器模块名='@deepseek-ai/dsh-mcp-manager'#配置里承载服务器表的那一行
可识传输=('stdio','streamable-http')


class 服务器条目:
    '列表与服务器页读的一条服务器：名字、配置、运行状态与没能启动的原因'
    def __init__(自身,名称:str,配置:dict,状态:str,错误:str):
        '只装这一条的事实'
        自身.名称=名称
        自身.配置=配置
        自身.状态=状态
        自身.错误=错误

    def 可编辑(自身)->bool:
        '表单读得懂这一条：传输认识，且不含 !!js 表达式'
        if 自身.配置.get('transport') not in 可识传输:
            return False
        return not 表单工具.含表达式(自身.配置)

    def 摘要(自身)->str:
        '列表上那一行地址：本地命令给命令，远端给 URL'
        if 自身.配置.get('transport')=='stdio':
            命令=自身.配置.get('command')
            return 命令 if isinstance(命令,str) else ''
        网址=自身.配置.get('url')
        return 网址 if isinstance(网址,str) else ''


class 连接器控制:
    '官方连接器与自定义 mcp 服务器的唯一状态主人。每次写入后广播 连接器变了'
    def __init__(自身,上下文:上下文):
        '从空闲状态开始'
        自身.上下文=上下文
        自身.状态={
            '状态':'idle',
            '官方':{},
            '服务器':[],
            '可用':False,
            '版本':客户端版本(),
            '失败':None,
            '忙碌':False,
            '可导航':False,
            '导入':{'阶段':'关闭'},
        }

    def 读快照(自身)->dict:
        '当前快照。两次变化之间是同一份'
        return 自身.状态

    def _发(自身,部分:dict):
        '合并一份字段并广播。界面醒来自己重读'
        下一=dict(自身.状态)
        下一.update(部分)
        自身.状态=下一
        自身.上下文.广播(连接器变了)

    def 后台(自身,操作:可调用):
        '把一件慢活放到 D4 线程里跑'
        线程调度器.启动线程('D4',操作,'连接器界面后台读取')

    def 刷新(自身):
        '重读官方连接器状态与服务器表'
        try:
            官方=自身._读官方()
            可用,服务器=自身._读服务器()
        except Exception as 错误:
            自身._发({'状态':'error','失败':str(错误),'忙碌':False})
            return
        自身._发({'状态':'ready','官方':官方,'可用':可用,'服务器':服务器,'失败':None,'忙碌':False,
            '可导航':自身.上下文.获取服务('pluginNavigation',False) is not None})

    def _读官方(自身)->dict:
        '官方连接器按包名收的安装状态：missing、installed 或 enabled'
        表={}
        for 项 in 自身.上下文.pluginManager.列出组合包():
            表[项['name']]=项
        结果={}
        for 条目 in 官方连接器清单:
            项=表.get(条目.包名)
            if 项 is None or 项.get('installed') is not True:
                结果[条目.包名]='missing'
            elif 项.get('enabled') is True:
                结果[条目.包名]='enabled'
            else:
                结果[条目.包名]='installed'
        return 结果

    def _管理器行(自身)->dict|None:
        '承载服务器表的那一行。没有配置编辑器或没有这一行时是 None'
        编辑器=自身.上下文.get('configEditor',False)
        if 编辑器 is None:
            return None
        for 行 in 编辑器.配置面():
            if 行['entry'].选项.get('name')==管理器模块名:
                return 行
        return None

    def _读服务器(自身)->tuple:
        '服务器表连同运行状态。没有管理器行时不可用'
        行=自身._管理器行()
        if 行 is None:
            return False,[]
        继承=行['inherited'] if isinstance(行['inherited'],dict) else {}
        覆盖=行['override'] if isinstance(行['override'],dict) else {}
        服务器表=dict(继承.get('servers') or {})
        服务器表.update(覆盖.get('servers') or {})
        管理器=自身.上下文.get('mcpManager',False)
        运行表={}
        if 管理器 is not None:
            for 视图 in 管理器.列出():
                运行表[视图['name']]=视图['status']
        服务器=[]
        for 名称,配置 in 服务器表.items():
            状态=运行表.get(名称)
            if 状态 is None:
                状态={'state':'disabled'}
            错误=''
            if 状态.get('state')=='failed':
                最近=状态.get('lastError')
                错误=最近 if isinstance(最近,str) else ''
            服务器.append(服务器条目(名称,配置,状态.get('state'),错误))
        return True,服务器

    def 服务器表(自身)->dict:
        '当前生效的服务器表。写入时以它为底'
        表={}
        for 项 in 自身.状态['服务器']:
            表[项.名称]=项.配置
        return 表

    def _写服务器表(自身,下一表:dict):
        '把整张服务器表写回管理器那一行。落盘由配置编辑器负责'
        行=自身._管理器行()
        if 行 is None:
            raise 连接器界面错误('这份部署没有 mcp 管理器行，服务器表无处可写')

        def 变更(当前:object,继承:object)->dict:
            '继承来的其他字段照抄，服务器表换成这一份'
            结果=dict(继承 if isinstance(继承,dict) else {})
            结果['servers']=下一表
            return 结果
        编辑器=自身.上下文.get('configEditor',False)
        编辑器.编辑(行['entry'],变更)

    ################################ 服务器 ################################

    def 保存(自身,草稿:服务器草稿,原名:object)->bool:
        '按草稿写一条服务器。名字改了就把旧名那条摘掉'
        try:
            表=自身.服务器表()
            原配置=表.get(原名) if 原名 is not None else None
            表[草稿.名称]=表单工具.写出条目(草稿,原配置)
            if 原名 is not None and 原名!=草稿.名称:
                表.pop(原名,None)
            自身._写服务器表(表)
        except Exception as 错误:
            自身._发({'失败':str(错误)})
            return False
        自身.刷新()
        return True

    def 删除(自身,名称:str)->bool:
        '从服务器表里删掉一台'
        try:
            表=自身.服务器表()
            表.pop(名称,None)
            自身._写服务器表(表)
        except Exception as 错误:
            自身._发({'失败':str(错误)})
            return False
        自身.刷新()
        return True

    def 设启用(自身,名称:str,启用:bool):
        '写一条服务器的 enabled。管理器按它起停实例'
        try:
            表=自身.服务器表()
            if 名称 not in 表:
                return
            配置=dict(表[名称])
            配置['enabled']=启用
            表[名称]=配置
            自身._写服务器表(表)
        except Exception as 错误:
            自身._发({'失败':str(错误)})
            return
        自身.刷新()

    ################################ 官方连接器 ################################

    def 打开组合包(自身,包名:str):
        '跳到插件页上这个组合包的详情'
        导航=自身.上下文.获取服务('pluginNavigation',False)
        if 导航 is None:
            raise 连接器界面错误('这份部署没有插件页导航，打不开组合包详情')
        导航.openBundle(包名)

    def 切换官方(自身,包名:str,启用:bool):
        '启停一个官方连接器的组合包'
        自身._发({'忙碌':True})
        try:
            自身.上下文.pluginManager.设置组合包启用(包名,启用)
        except Exception as 错误:
            自身._发({'失败':str(错误),'忙碌':False})
            return
        自身.刷新()

    def 安装官方(自身,标识:str):
        '按当前版本装一个官方连接器。装包在别的线程里跑，界面不堵'
        版本=自身.状态['版本']
        条目=None
        for 候选条目 in 官方连接器清单:
            if 候选条目.标识==标识:
                条目=候选条目
        if 条目 is None or 版本 is None:
            return
        规格=条目.包名+'@'+版本
        自身._发({'忙碌':True})

        def 跑安装():
            '装完或失败都重读一次状态'
            try:
                自身.上下文.pluginManager.安装组合包(规格)
            except Exception as 错误:
                自身._发({'失败':str(错误),'忙碌':False})
                return
            自身.刷新()
        自身.后台(跑安装)

    ################################ 导入 ################################

    def 扫描导入(自身):
        '读两台工具的配置文件，摊成预览。读在别的线程里跑'
        自身._发({'导入':{'阶段':'扫描中'}})

        def 跑扫描():
            '读文件并摊成预览表'
            主目录=主目录路径工具.解析主目录()
            try:
                来源=[]
                for 适配器 in 适配器表:
                    路径=适配器['定位'](自身._继承变量,主目录)
                    try:
                        文件=open(路径,'r',encoding='utf-8')
                        try:
                            文本=文件.read()
                        finally:
                            文件.close()
                    except FileNotFoundError:
                        阅读={'state':'missing'}
                    except OSError:
                        阅读={'state':'unreadable','reason':'access'}
                    else:
                        try:
                            找到=适配器['读取'](文本)
                        except (ValueError,TypeError):
                            #解析器的消息会引到文件原文，原文可能有密钥，所以失败原因只记成解析不了
                            阅读={'state':'unreadable','reason':'syntax'}
                        else:
                            服务器=[]
                            for 项 in 找到:
                                if 'blocked' in 项:
                                    服务器.append(项)
                                    continue
                                if 项['transport']=='stdio':
                                    草稿=服务器草稿(
                                        名称=项['name'],传输='stdio',命令=项['command'],
                                        参数='\n'.join(项['args']),工作目录=项['cwd'],
                                    )
                                else:
                                    草稿=服务器草稿(名称=项['name'],网址=项['url'])
                                阻断=None
                                if any(行=='' or 行!=行.strip() for 行 in 草稿.参数.split('\n') if 行!=''):
                                    阻断={'kind':'entry','detail':'args'}
                                if 阻断 is None:
                                    #管理器把这些文本里的 ${…} 当凭据引用展开，导入写不出这种引用
                                    for 文本项 in [草稿.命令,草稿.参数,草稿.工作目录,草稿.网址]:
                                        if 表达式模式.search(文本项) is not None:
                                            阻断={'kind':'template'}
                                            break
                                if 阻断 is None:
                                    问题=表单工具.校验草稿(草稿,())
                                    if len(问题)>0:
                                        阻断={'kind':'draft','problems':tuple(问题)}
                                候选={'name':项['name'],'project':项['project'],'disabled':项['disabled']}
                                if 阻断 is not None:
                                    候选['blocked']=阻断
                                else:
                                    候选['draft']=草稿
                                服务器.append(候选)
                            阅读={'state':'read','servers':服务器}
                    来源.append({'种类':适配器['种类'],'路径':路径,'reading':阅读})
                预览=自身._摊预览(来源,主目录)
            except Exception as 错误:
                自身._发({'导入':{'阶段':'失败','说明':str(错误)}})
                return
            自身._发({'导入':{'阶段':'预览','预览':预览}})
        自身.后台(跑扫描)

    def _继承变量(自身,名称:str)->str|None:
        '进程继承下来的环境变量。`.env` 里的值不算，两台工具也都不读它'
        条目=启动环境工具.取启动环境(自身.上下文).从中取(名称,(来源_进程,))
        return None if 条目 is None else 条目['value']

    def _摊预览(自身,来源:list,主目录:str)->dict:
        '把读到的来源摊成界面要的那一份，并算好默认勾选'
        文件=[]
        条目表=[]
        目录候选=[]
        for 一份 in 来源:
            阅读=一份['reading']
            绝对=os.path.abspath(一份['路径'])
            家=os.path.abspath(主目录)
            if 绝对==家:
                显示='~'
            elif 绝对.startswith(家+os.sep):
                显示='~'+os.sep+os.path.relpath(绝对,家)
            else:
                显示=os.path.basename(绝对)
            项={'种类':一份['种类'],'路径':显示,
                '状态':阅读['state']}
            if 阅读['state']=='unreadable':
                项['原因']=阅读['reason']
            if 阅读['state']=='read':
                列出=[]
                for 候选项 in 阅读['servers']:
                    标识=一份['种类']+'|'+(候选项['project'] or '')+'|'+候选项['name']
                    持有=自身._已持有(候选项)
                    条目表.append({'标识':标识,'名称':候选项['name'],'项目':候选项['project'],
                        '停用':候选项['disabled'],'阻断':候选项.get('blocked'),
                        '草稿':候选项.get('draft'),'已持有':持有})
                    if not 持有:
                        列出.append(标识)
                    if 候选项['project'] is not None:
                        目录候选.append(候选项['project'])
                项['条目']=列出
            文件.append(项)
        存在=set()
        for 路径 in dict.fromkeys(目录候选):
            if os.path.isdir(路径):
                存在.add(路径)
        for 项 in 条目表:
            项目=项['项目']
            if 项['阻断'] is None and 项目 is not None and 项目 not in 存在:
                项['阻断']={'kind':'directory'}
        选中={}
        for 项 in 条目表:
            if 项['阻断'] is not None or 项['停用'] or 项['项目'] is not None or 项['已持有']:
                continue
            if 项['名称'] in 选中:
                continue
            选中[项['名称']]=项['标识']
        return {'文件':文件,'条目':条目表,'选中':选中}

    def _已持有(自身,候选项:dict)->bool:
        '服务器表里已经有同一台：同名的可编辑行，且地址或命令一致'
        if 'draft' not in 候选项:
            return False
        写法=表单工具.写出条目(候选项['draft'])
        for 行 in 自身.状态['服务器']:
            if 行.名称!=候选项['name'] or not 行.可编辑():
                continue
            for 键 in ('transport','url','command','args','cwd'):
                if 写法.get(键)!=行.配置.get(键):
                    return False
            return True
        return False

    def 执行导入(自身,选中:dict):
        '把选中的服务器逐台写成新行。一台失败不影响其余'
        导入=自身.状态['导入']
        if 导入['阶段']!='预览':
            return
        预览=导入['预览']
        try:
            表=自身.服务器表()
            结果=[]
            for 项 in 预览['条目']:
                if 选中.get(项['名称'])!=项['标识'] or 项['阻断'] is not None:
                    continue
                草稿=项['草稿']
                if 草稿 is None or 草稿.名称 in 表:
                    结果.append({'名称':项['名称'],'结果':'跳过',
                        '说明':'这一条已变化，或名称已被占用'})
                    continue
                表[草稿.名称]=表单工具.写出条目(草稿)
                结果.append({'名称':项['名称'],'结果':'已导入','说明':''})
            自身._写服务器表(表)
        except Exception as 错误:
            自身._发({'导入':{'阶段':'失败','说明':str(错误)}})
            return
        自身.刷新()
        自身._发({'导入':{'阶段':'完成','预览':预览,'结果':结果}})

    def 关闭导入(自身):
        '收起导入对话框'
        自身._发({'导入':{'阶段':'关闭'}})
