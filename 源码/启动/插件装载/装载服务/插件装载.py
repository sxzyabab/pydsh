'配置档插件装载服务：服务登记、装载变更事务、包管理运行与配置档重载'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,threading
from ....基础设施.通用工具 import 紧凑json编码
from uuid import uuid4 as 生成uuid4
from ....依赖.schemastery import 字符串字段,正整数字段,列表字段
from ....工具.原子写入 import 写锁工具,原子替换工具
from ....依赖.cordis import 服务
from ...app启动 import 读取配置清单
from ..安装流程.安装失败 import 分类安装失败
from ..安装流程.配置补丁 import 读取配置补丁,调和配置补丁
from ..注册表与操作.注册表 import npmmirror注册表,规范化注册表
from ..注册表与操作.操作 import 组合包清单,保存清单,运行配置档包管理
from ..异常 import 装载失败
from .变更事务 import _变更事务
from .查询面 import _查询面,读取错误消息,构造装载错误
from .规格检查 import _规格检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '装载服务','配置','恢复文件名',
]

恢复文件名=('package.json','pnpm-lock.yaml')#安装失败时恢复的文件

配置={
    'pnpmCommand':字符串字段(默认值='pnpm'),
    'outputBytes':正整数字段(默认值=16384),
    'inspectTimeoutMs':正整数字段(默认值=20000,最小=1000),
    'idleTimeoutMs':正整数字段(默认值=600000,最小=1000),
    'registry':字符串字段(可空=True,默认值=None),
    'fallbackRegistries':列表字段(字符串字段(),默认值=[npmmirror注册表]),
}

class 装载服务(_查询面,_规格检查,_变更事务,服务):
    '管理配置档文件并应用其声明的重载生命周期'
    依赖=['loader','profileContext']#框架依赖槽
    Config=配置#框架配置槽

    def __init__(自身,上下文:上下文,配置值:dict):
        '登记 pluginManager 并记下配置档事实'
        super().__init__(上下文,'pluginManager')#服务键线协议
        纤程=上下文.纤程
        插件配置=纤程.插件配置 if 纤程 is not None else None
        自身.拥有条目标识=插件配置.编号 if 插件配置 is not None else None
        自身.拥有上下文=上下文
        自身.配置档=上下文.profileContext#跨包 dict
        自身.输出字节=配置值['outputBytes']#诊断上限
        自身.检查超时毫秒=配置值['inspectTimeoutMs']
        自身.空闲超时毫秒=配置值['idleTimeoutMs']
        自身.包管理命令=配置值['pnpmCommand']
        注册表值=配置值['registry']#配置模式给首选注册表补默认 None
        自身.注册表配置={
            'registry':None if 注册表值 is None else 规范化注册表(注册表值),
            'fallbackRegistries':[规范化注册表(注册表项) for 注册表项 in 配置值['fallbackRegistries']],
        }
        自身.包操作事件集=set()
        自身.安装控制表={}
        def 拆除工厂()->可调用:
            '包取消拆除工厂'
            def 拆除():
                '等包操作结束'
                for 事件 in list(自身.包操作事件集):
                    事件.wait()
            return 拆除
        上下文.副作用(拆除工厂,'plugin-manager: package cancellation')

    def 运行包管理(自身,参数列表:list,信号:object=None,请求标识:object=None)->dict:
        '在配置档内跑一条 pnpm，并把输出流式发为 install-log 块'
        #记下作业身份。服务执行不在这里激活；调用方信号是唯一截止
        作业标识=str(生成uuid4())
        参数行=['pnpm']+list(参数列表)
        工作目录=自身.配置档['dir']
        身份={} if 请求标识 is None else {'requestId':请求标识}
        完成=threading.Event()
        自身.包操作事件集.add(完成)
        包管理=自身.配置档.get('packageManager') or {'command':自身.包管理命令}
        选项=dict(包管理)
        选项['execution']='service'
        选项['outputBytes']=自身.输出字节
        选项['idleTimeoutMs']=自身.空闲超时毫秒
        选项['activateNewBundles']=False#不在此激活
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
        '把配置档文件放回；pnpm 已退出后调用'
        for 路径,内容 in 文件内容表.items():
            if 内容 is None:
                try:
                    os.remove(路径)
                except FileNotFoundError:
                    pass
            else:
                原子替换工具.原子写文件(路径,内容,{'mode':0o600})

    def 选择组合包(自身,名称:str,启用:bool):
        '改写 dsh.profile.bundles 有序列表'
        清单=读取配置清单('dsh',自身.配置档['dir'])
        先前=list(((清单.get('dsh') or {}).get('profile') or {}).get('bundles') or [])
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
        配置档段=dict(清单.get('dsh') or {})
        配置段=dict(配置档段.get('profile') or {})
        配置段['bundles']=组合包
        配置档段['profile']=配置段
        清单=dict(清单)
        清单['dsh']=配置档段
        保存清单(自身.配置档['dir'],清单)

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
            选中组合包名=list(((读取配置清单('dsh',自身.配置档['dir']).get('dsh') or {}).get('profile') or {}).get('bundles') or [])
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
        return 调和配置补丁(自身.拥有上下文.根,读取配置补丁('dsh',自身.配置档),'dsh',必需编号)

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
        return 写锁工具.带文件锁(os.path.join(自身.配置档['dir'],'package.json'),持锁)

default=装载服务#Cordis 默认导出
