'配置档插件装载服务：服务登记、装载变更事务、包管理运行与配置档重载'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,threading
from ....基础设施.通用工具 import 紧凑json编码
from uuid import uuid4 as 生成uuid4
from pydantic import BaseModel,ConfigDict,Field
from ....工具.原子写入 import 写锁工具,原子替换工具
from ....依赖.cordis import 服务
from ...app启动 import 读取配置清单
from ..安装流程.安装失败 import 分类安装失败
from ..安装流程.配置补丁 import 读取配置补丁,调和配置补丁
from ..注册表与操作.注册表 import PyPI镜像索引,规范化注册表
from ..注册表与操作.操作 import 组合包清单,运行配置档包管理,配置档解释器
from ..配置档.已装组合包 import 写入配置组合包
from ..配置档.插件声明 import 模块可寻址,插件入口点组
from ..配置档.模块回退 import 装上配置档路径,摘掉配置档路径
from ..异常 import 装载失败
from .变更事务 import _变更事务
from .查询面 import _查询面,读取错误消息,构造装载错误
from .规格检查 import _规格检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '装载服务','装载配置','恢复文件名',
]

恢复文件名=('pyproject.toml','pip.lock')#安装失败时恢复的文件

class 装载配置(BaseModel):
    '配置档包管理的命令与各项时限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    包管理命令:str|None=Field(None,alias='pipCommand',description='包管理可执行名；省略用配置档 venv 的解释器')
    输出字节:int=Field(16384,alias='outputBytes',ge=1,description='诊断输出的字节上限')
    检查超时毫秒:int=Field(20000,alias='inspectTimeoutMs',ge=1000,description='一次规格检查的墙钟上限')
    空闲超时毫秒:int=Field(600000,alias='idleTimeoutMs',ge=1000,description='空闲多久后回收包管理进程')
    注册表:str|None=Field(None,alias='registry',description='首选索引源，省略则用内置')
    后备注册表:tuple[str,...]=Field((PyPI镜像索引,),alias='fallbackRegistries',description='按序尝试的备用索引源')

class 装载服务(_查询面,_规格检查,_变更事务,服务):
    '管理配置档文件并应用其声明的重载生命周期'
    依赖=['loader','profileContext']#框架依赖槽
    Config=装载配置#框架配置槽

    def __init__(自身,上下文:上下文,配置值:装载配置):
        '登记 pluginManager 并记下配置档事实'
        super().__init__(上下文,'pluginManager')#服务键线协议
        纤程=上下文.纤程
        插件配置=纤程.插件配置 if 纤程 is not None else None
        自身.拥有条目标识=插件配置.编号 if 插件配置 is not None else None
        自身.拥有上下文=上下文
        自身.配置档=上下文.profileContext#跨包 dict
        自身.输出字节=配置值.输出字节#诊断上限
        自身.检查超时毫秒=配置值.检查超时毫秒
        自身.空闲超时毫秒=配置值.空闲超时毫秒
        自身.包管理命令=配置值.包管理命令
        注册表值=配置值.注册表#缺席时用内置首选
        自身.注册表配置={
            'registry':None if 注册表值 is None else 规范化注册表(注册表值),
            'fallbackRegistries':[规范化注册表(注册表项) for 注册表项 in 配置值.后备注册表],
        }
        自身.包操作事件集=set()
        自身.安装控制表={}
        自身.配置档路径已挂=False
        自身._装配置档路径()
        自身._装可寻址判定()
        def 拆除工厂()->可调用:
            '包取消拆除工厂'
            def 拆除():
                '等包操作结束，再摘掉配置档路径'
                for 事件 in list(自身.包操作事件集):
                    事件.wait()
                自身._摘配置档路径()
            return 拆除
        上下文.副作用(拆除工厂,'plugin-manager: package cancellation')

    def 解释器(自身)->str:
        '本配置档的包管理可执行名。省略时用配置档 venv 的解释器'
        if 自身.包管理命令 is not None:
            return 自身.包管理命令
        return 配置档解释器(自身.配置档['dir'])

    def _装配置档路径(自身):
        '把配置档 venv 的库目录挂到 sys.path 末尾，装进去的插件才 import 得到'
        自身.配置档路径已挂=装上配置档路径(自身.配置档['dir'])

    def _摘配置档路径(自身):
        '拆除时摘掉自己挂上的那条路径。不是自己挂的就不动'
        if 自身.配置档路径已挂 is not True:
            return
        自身.配置档路径已挂=False
        摘掉配置档路径(自身.配置档['dir'])

    def _装可寻址判定(自身):
        '给加载器装上裸模块可寻址判定：只有发行版声明过的插件模块才能被导入'
        加载器对象=自身.拥有上下文.获取服务('加载器',False)
        if 加载器对象 is None:
            return
        目录=自身.配置档['dir']
        def 判定(模块名:str)->str|None:
            '不可寻址时给出原因，可寻址时没有'
            if 模块可寻址(模块名,目录):
                return None
            return ('插件模块 '+模块名+' 没有被提供它的发行版声明为可寻址；'
                    +'该发行版必须在 '+插件入口点组+' 入口点组里声明这个模块')
        加载器对象.可寻址判定=判定

    def 运行包管理(自身,参数列表:list,信号:object=None,请求标识:object=None)->dict:
        '在配置档内跑一条 pip，并把输出流式发为 install-log 块'
        #记下作业身份。服务执行不在这里激活；调用方信号是唯一截止
        作业标识=str(生成uuid4())
        参数行=[自身.解释器(),'-m','pip']+list(参数列表)
        工作目录=自身.配置档['dir']
        身份={} if 请求标识 is None else {'requestId':请求标识}
        完成=threading.Event()
        自身.包操作事件集.add(完成)
        选项={'execution':'service','outputBytes':自身.输出字节,'idleTimeoutMs':自身.空闲超时毫秒,'activateNewBundles':False}
        if 信号 is not None:#调用方自己的截止
            选项['signal']=信号
        def 输出回调(文本:str,流名:str):
            '转发日志块'
            块=dict(身份)
            块.update({'jobId':作业标识,'argv':参数行,'cwd':工作目录,'stream':流名,'text':文本})
            自身.拥有上下文.广播('plugin-manager/install-log',块)
        选项['onOutput']=输出回调
        上下文={
            'profile':自身.配置档.get('name'),
            'dir':自身.配置档['dir'],
            'installAnchor':自身.配置档['installAnchor'],
            'cwd':自身.配置档.get('cwd') or 自身.配置档['dir'],
            'home':自身.配置档.get('home'),
        }
        try:
            #每段输出和空的收尾都广播 install-log；非成功时按日志分类
            结果=运行配置档包管理(上下文,参数列表,选项)
            退出=结果['exitCode']
            尾=dict(身份)
            尾.update({'jobId':作业标识,'argv':参数行,'cwd':工作目录,'stream':'stdout','text':'','exitCode':退出})
            自身.拥有上下文.广播('plugin-manager/install-log',尾)
            if 结果.get('exitCode')==0 and 结果.get('timedOut') is not True:
                return 结果
            分类=dict(结果)
            事实={'log':结果.get('output') or ''}
            if 结果.get('timedOut') is True:
                事实['timedOut']=True
            分类['kind']=分类安装失败(事实)
            return 分类
        except Exception as 错误:
            错块=dict(身份)
            错块.update({'jobId':作业标识,'argv':参数行,'cwd':工作目录,'stream':'stderr','text':读取错误消息(错误),'exitCode':None})
            自身.拥有上下文.广播('plugin-manager/install-log',错块)
            raise
        finally:
            完成.set()
            自身.包操作事件集.discard(完成)

    def 读取恢复文件(自身)->dict:
        '安装可能改写的配置档文件当前内容；缺失为 None'
        文件内容表={}
        for 文件名 in 恢复文件名:
            路径=os.path.join(自身.配置档['dir'],文件名)
            if os.path.exists(路径):
                句柄=open(路径,'r',encoding='utf-8')
                try:
                    文件内容表[路径]=句柄.read()
                finally:
                    句柄.close()
            else:
                文件内容表[路径]=None
        return 文件内容表

    def 恢复文件(自身,文件内容表:dict):
        '把配置档文件放回；pip 已退出后调用'
        for 路径,内容 in 文件内容表.items():
            if 内容 is None:
                try:
                    os.remove(路径)
                except FileNotFoundError:
                    pass
            else:
                原子替换工具.原子写文件(路径,内容)

    def 选择组合包(自身,名称:str,启用:bool):
        '改写配置档的组合包有序列表'
        清单=读取配置清单('pydsh',自身.配置档['dir'])
        先前=list(清单.组合包)
        if (启用 or 名称 not in 先前) and 组合包清单(名称,自身.配置档['dir'],自身.配置档['installAnchor']) is None:
            raise 装载失败('not-bundle')
        if (not 启用) and 名称 in 先前:
            if 自身.判定保护装载(名称):
                raise 装载失败('management-required')
        if 启用:
            组合包=先前 if 名称 in 先前 else 先前+[名称]
        else:
            组合包=[候选名 for 候选名 in 先前 if 候选名!=名称]
        if 紧凑json编码(先前)==紧凑json编码(组合包):
            return
        写入配置组合包(自身.配置档['dir'],清单,组合包)

    def 执行配置事务(自身,操作:可调用)->object:
        '有 HMR 则经独占队列跑配置变更'
        热=getattr(自身.拥有上下文,'hmr',None)
        def 执行()->object:
            '跑配置变更'
            return 操作()
        if 热 is None:
            return 执行()
        独占=getattr(热,'独占运行',None) or getattr(热,'runExclusive',None)
        if 独占 is None:#尚未迁入
            return 执行()
        return 独占(执行)

    def 刷新包(自身):
        '无热更新且仍有已取消选择的启动组合包时保留旧包表，否则刷新'
        if getattr(自身.拥有上下文,'hmr',None) is None:
            选中组合包名=list(读取配置清单('pydsh',自身.配置档['dir']).组合包)
            启动中=list(自身.配置档.get('startedBundles') or [])
            if any(组合包名 not in 选中组合包名 for 组合包名 in 启动中):
                return
        插件包账=getattr(自身.拥有上下文,'pluginPackages',None)
        if 插件包账 is not None and hasattr(插件包账,'刷新'):
            插件包账.刷新()#最新世代

    def 重载配置档(自身,必需编号:list|None=None)->list:
        '调和配置档补丁；无 HMR 则空警告'
        if 必需编号 is None:
            必需编号=[]
        if getattr(自身.拥有上下文,'hmr',None) is None:
            return []
        return 调和配置补丁(自身.拥有上下文.根,读取配置补丁('pydsh',自身.配置档),'pydsh',必需编号)

    def 执行装载变更(自身,操作:可调用,请求:dict,原因:str)->dict:
        '持配置档清单锁跑一次变更并发 plugin-manager/changed'
        def 持锁()->dict:
            '持锁体'
            结果=dict(请求)
            结果['application']='applied' if getattr(自身.拥有上下文,'hmr',None) is not None else 'restart-required'
            try:
                应用=操作(结果)#可能改 application
                if 应用 is not None:
                    结果['application']=应用
            except Exception as 错误:
                结果['application']='failed'
                结果['error']=构造装载错误(错误)
            自身.拥有上下文.广播('plugin-manager/changed',{'reason':原因})
            return 结果
        return 写锁工具.带文件锁(os.path.join(自身.配置档['dir'],'pyproject.toml'),持锁)

default=装载服务#Cordis 默认导出
