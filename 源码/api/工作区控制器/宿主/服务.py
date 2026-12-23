'宿主工作区远程拥有者：显式命令与重连安全状态'
from __future__ import annotations
import os,sys
from typing import TYPE_CHECKING as 仅类型检查
import ntpath as 窗口路径
import posixpath as 正斜杠路径
from ....工具.原生命令 import 运行原生命令
from ....基础设施.通用工具 import 重载运算符
from ....依赖.cordis import 服务
from ....api.远程访问 import 访问资源
from .命令 import 工作区命令
from .提要 import (
    工作区提要,投影工作区,工作区基线,
    基线帧,更新帧,移除帧,顺序帧,归档帧,钉住帧,替换帧,
)
from .目录选择器 import 目录选择器控制器
from .默认目录 import 校验文档目录
from .默认工作区 import 默认工作区目录名
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['配置模式','配置','工作区控制器']

class 配置模式:
    '首次使用目录策略。超时缺省 10000 毫秒，文档目录可以不给'

    def 校验数据(自身,配置:dict|None=None)->dict:
        '补上超时默认值。文档目录给出时必须是字符串，超时必须是大于等于 1 的整数'
        if 配置 is None:
            配置={}
        if not isinstance(配置,dict):
            raise TypeError('工作区控制器配置必须是字典')
        结果={'documentsDirectory':None,'documentsLookupTimeoutMs':10000}
        if 'documentsDirectory' in 配置 and 配置['documentsDirectory'] is not None:
            目录=配置['documentsDirectory']
            if not isinstance(目录,str):
                raise TypeError('documentsDirectory 必须是字符串')
            结果['documentsDirectory']=目录
        if 'documentsLookupTimeoutMs' in 配置 and 配置['documentsLookupTimeoutMs'] is not None:
            超时=配置['documentsLookupTimeoutMs']
            if isinstance(超时,bool) or (not isinstance(超时,int)) or 超时<1:#布尔是 int 的子类
                raise TypeError('documentsLookupTimeoutMs 必须是大于等于 1 的自然数')
            结果['documentsLookupTimeoutMs']=超时
        return 结果

    @重载运算符('()')
    def 解析配置(自身,配置:dict|None=None)->dict:
        '直接调用时同样解析'
        return 自身.校验数据(配置)


配置=配置模式()#类上的 Config


class 工作区控制器(服务):
    '生成远程 workspace 命名空间的宿主服务'
    依赖=['remoteAccess','workspaceRegistry']#访问过滤、工作区登记
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '登记命令、提要，并挂上目录选择子插件'
        super().__init__(上下文,'workspaceController')
        自身.配置=工作区控制器.Config(配置值)
        if 自身.配置['documentsDirectory'] is not None:
            校验文档目录(自身.配置['documentsDirectory'])#覆盖值在启动时就要完全限定
        自身.命令=工作区命令(上下文)
        自身.提要=工作区提要(上下文)
        上下文.启动插件(目录选择器控制器)#后端没接上时不回答挑选动词

    def 创建工作区(自身,请求:dict)->dict:
        '创建或幂等解析一个已有目录上的工作区'
        工作区,新建=自身.命令.创建(请求)
        return {'workspace':工作区.转字典(),'created':新建}

    def 初始化默认工作区(自身,信号:object)->dict|None:
        '首次使用时准备默认工作区。目录名固定，不创建会话'

        def 解析默认目录()->str:
            '在文档目录下拼出默认工作区路径，不创建文件'
            平台=sys.platform
            路径模块=窗口路径 if 平台=='win32' else 正斜杠路径
            目录=自身.配置['documentsDirectory']
            #没有部署覆盖时向操作系统要文档目录
            if 目录 is None:
                if 平台=='darwin':
                    输出=运行原生命令('osascript',[
                        '-e','POSIX path of (path to documents folder from user domain without folder creation)',
                    ],None)
                elif 平台=='win32':
                    输出=运行原生命令('powershell.exe',[
                        '-NoLogo','-NoProfile','-NonInteractive','-Command',
                        '[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); '
                        +'[Environment]::GetFolderPath([Environment+SpecialFolder]::MyDocuments, '
                        +'[Environment+SpecialFolderOption]::DoNotVerify)',
                    ],None)
                elif 平台=='linux':
                    输出=运行原生命令('xdg-user-dir',['DOCUMENTS'],None)
                else:
                    raise RuntimeError('系统文档目录在 '+平台+' 上不可用')
                目录=输出['stdout']
                while 目录.endswith('\n') or 目录.endswith('\r'):
                    目录=目录[:-1]
                家=路径模块.normpath(os.path.expanduser('~'))
                if 目录=='' or (平台=='linux' and 路径模块.normpath(目录)==家):#关掉或回到家目录
                    raise RuntimeError('系统文档目录不可用')
            目录=校验文档目录(目录,平台)
            return 路径模块.join(目录,'deepseek-harness',默认工作区目录名)

        工作区=自身.ctx.workspaceRegistry.初始化默认(解析默认目录)
        if 工作区 is None:#这次不具备首次使用条件
            return None
        return {'workspace':投影工作区(工作区).转字典()}

    def 重命名工作区(自身,请求:dict)->dict:
        '把工作区改成不重复的非空白标题'
        return {'workspace':自身.命令.改名(请求).转字典()}

    def 删除工作区(自身,请求:dict)->dict:
        '去掉工作区登记，文件和会话仍留着'
        自身.命令.删除(请求)
        return {'deleted':True}

    def 插入工作区到前面(自身,请求:dict)->dict:
        '移动工作区在登记显示顺序中的位置'
        return {'workspaceIds':list(自身.命令.插入到前面(请求))}

    def 插入会话到前面(自身,请求:dict)->dict:
        '移动一个已入账会话在工作区里的位置'
        return {'workspace':自身.命令.按锚重排会话(请求).转字典()}

    def 归档会话(自身,请求:dict)->dict:
        '把已知会话从工作区分组面上藏起来'
        return {'archivedSessionIds':list(自身.命令.归档会话(请求))}

    def 取消归档会话(自身,请求:dict)->dict:
        '把已归档会话放回分组面'
        return {'archivedSessionIds':list(自身.命令.取消归档会话(请求))}

    def 钉住会话(自身,请求:dict)->dict:
        '把未归档会话钉到未钉会话前面'
        return {'pinnedSessionIds':list(自身.命令.钉住会话(请求))}

    def 取消钉住会话(自身,请求:dict)->dict:
        '去掉钉住，不改已保存的会话顺序'
        return {'pinnedSessionIds':list(自身.命令.取消钉住会话(请求))}

    def 跟随工作区(自身,信号:object):
        '先给一份过滤后的基线，再给有序增量。非所有者只看见 allows 放行的工作区和会话'
        访问=自身.ctx.remoteAccess
        交付过的标识=set()#这一代交给过、还没移除的工作区

        def 可见(工作区号:str)->bool:
            '这份工作区对当前调用方是否可见'
            return 访问.是否允许(访问资源('workspace',工作区号))

        def 留下可见会话(会话标识列:tuple)->tuple:
            '留下当前调用方能看见的会话'
            结果=[]
            for 会话标识 in 会话标识列:
                if 访问.是否允许(访问资源('session',会话标识)):
                    结果.append(会话标识)
            return tuple(结果)

        def 过滤(基线:工作区基线)->工作区基线:
            '只留可见工作区，并把它记成这一代已交付的集合'
            可见行=[]
            for 工作区行 in 基线.工作区行:
                if 可见(工作区行.工作区号):
                    可见行.append(工作区行)
            交付过的标识.clear()#按这份基线重新记
            for 工作区行 in 可见行:
                交付过的标识.add(工作区行.工作区号)
            投影=[]
            for 工作区行 in 可见行:
                投影.append(工作区行.换会话(留下可见会话(工作区行.会话号)))
            return 工作区基线(
                tuple(投影),
                留下可见会话(基线.归档会话号),
                留下可见会话(基线.钉住会话号),
            )

        #提要帧里没有 replace，可见性丢失时合成整份替换
        for 帧 in 自身.提要.跟随(信号):
            if type(帧) is 基线帧:
                yield 基线帧(过滤(帧.基线)).转字典()
            elif type(帧) is 更新帧:
                工作区号=帧.工作区.工作区号
                if 可见(工作区号):
                    交付过的标识.add(工作区号)
                    yield 更新帧(帧.工作区.换会话(留下可见会话(帧.工作区.会话号))).转字典()
                elif 工作区号 in 交付过的标识:#曾经交付，现在不再可见
                    yield 替换帧(过滤(自身.提要.读取基线())).转字典()#整份替换，不用 remove
            elif type(帧) is 移除帧:
                if 帧.工作区号 in 交付过的标识:#只通知收过这一行的一方
                    交付过的标识.remove(帧.工作区号)
                    yield 帧.转字典()
            elif type(帧) is 顺序帧:
                #已交付的工作区变得不可见时，不能用去掉一行表达
                需要替换=False
                for 工作区号 in 帧.工作区号:
                    if 工作区号 in 交付过的标识 and (not 可见(工作区号)):
                        需要替换=True
                        break
                if 需要替换:
                    yield 替换帧(过滤(自身.提要.读取基线())).转字典()
                else:
                    可见号=[]
                    for 工作区号 in 帧.工作区号:
                        if 可见(工作区号):
                            可见号.append(工作区号)
                    yield 顺序帧(tuple(可见号)).转字典()
            elif type(帧) is 归档帧:
                yield 归档帧(留下可见会话(帧.归档会话号)).转字典()
            elif type(帧) is 钉住帧:
                yield 钉住帧(留下可见会话(帧.钉住会话号)).转字典()
            else:
                raise RuntimeError('不应到达的工作区跟随帧：'+type(帧).__name__)


default=工作区控制器#类插件
