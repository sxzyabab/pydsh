'''启动 TUI：先探测终端，再建树，再进主循环'''
from __future__ import annotations
import os,subprocess,sys
from dataclasses import dataclass as 数据类
from ...工具.主目录路径 import 主目录路径工具
from ...启动.app启动 import 加载分层环境
from ..嵌入式 import 嵌入树,模型选项
from .应用.应用 import 应用
from .应用.应用会话面 import 应用会话面
from .平台.终端 import 终端
from .应用.提问 import 终端提问提供方
from .异常 import TUI应用错误

__all__=['启动器','启动参数']

@数据类(frozen=True)
class 启动参数:
    'dsh tui 自己的旗标：工作根与要恢复的会话号，未给时为 None'
    工作根:str|None=None
    恢复会话号:str|None=None

    @classmethod
    def 从令牌(类,令牌:list)->启动参数:
        '从命令行令牌解析旗标；遇到不认识的参数或缺少取值就报错退出'
        工作根=None
        恢复会话号=None
        下标=0
        while 下标<len(令牌):
            当前=令牌[下标]
            if 当前 in ('-h','--help'):
                sys.stdout.write('用法: dsh tui [--resume <会话号>] [--cwd <目录>]\n')
                raise SystemExit(0)
            if 当前=='--resume':
                if 下标+1>=len(令牌):
                    启动参数.报错('--resume 需要一个会话号')
                恢复会话号=令牌[下标+1]
                下标+=2
                continue
            if 当前=='--cwd':
                if 下标+1>=len(令牌):
                    启动参数.报错('--cwd 需要一个目录')
                工作根=令牌[下标+1]
                下标+=2
                continue
            启动参数.报错('dsh tui 不认识参数 '+当前)
        return 类(工作根,恢复会话号)

    @staticmethod
    def 解析(令牌:list)->tuple:
        '命令行入口的适配：调用方按位置解包工作根与会话号'
        参数=启动参数.从令牌(令牌)
        return 参数.工作根,参数.恢复会话号

    @staticmethod
    def 报错(消息:str):
        '写一行标准错误后退出'
        sys.stderr.write('错误：'+消息+'\n')
        raise SystemExit(2)

class 启动器:
    '一次 TUI 启动的全部步骤：探测终端、建树、开会话、进主循环、拆除与重启'
    @staticmethod
    def 进度(文本:str):
        '往 stderr 打一行进度。进备用屏之前，屏幕上只有这些字'
        sys.stderr.write('pydsh tui: '+文本+'\n')
        sys.stderr.flush()

    @staticmethod
    def 启动(工作根:str|None=None,恢复会话号:str|None=None):
        '探测终端、建树、开会话或恢复、登记提问提供方、进主循环、最后拆除'
        # 两个入口参数先收成启动参数，后续只读它的字段
        参数=启动参数(工作根,恢复会话号)
        # 终端不合格就拒绝，然后加载环境
        启动器.进度('检查终端')
        终端().探测()
        启动器.进度('加载环境')
        加载分层环境('pydsh')
        主目录=主目录路径工具.解析主目录()
        目录=os.getcwd() if 参数.工作根 is None else 参数.工作根
        树=None
        登记拆除=None
        重启会话号=None
        try:
            # 建树，没有默认模型就停
            启动器.进度('建树，起基础插件')
            收下的条目=[]

            def 收集(标题:str,结果:list):
                '收集器只留条数'
                收下的条目.extend(结果)

            树=嵌入树(主目录,目录,收集=收集)
            树.开始()
            启动器.进度(f'树已建好，{len(收下的条目)} 条插件')
            模型=树.取服务('agentDefaultModel')
            if 模型 is None:
                raise TUI应用错误('这棵树没有 agentDefaultModel 服务，起不了会话')
            选择=模型.当前选择()
            选项=模型选项(选择.提供方,选择.模型)
            # 无恢复号开新会话，否则按号恢复
            if 参数.恢复会话号 is None:
                启动器.进度(f'开会话 {选项.提供方}/{选项.模型}')
                智能体=树.开会话(提供方=选项.提供方,模型=选项.模型)
            else:
                启动器.进度(f'恢复会话 {参数.恢复会话号}')
                智能体=启动器.恢复会话(树,参数.恢复会话号,选项)
            # 提问挂上后才进主循环
            应用对象=应用(树,智能体,树.取服务('commands'))
            登记拆除=启动器.挂提问提供方(树,应用对象)
            启动器.进度('进入终端界面')
            应用对象.跑(树.开始())
            if 应用对象.要重启:
                重启会话号=应用对象.活动.智能体.session.id
        # 先摘提问提供方，再拆树
        finally:
            if 登记拆除 is not None:
                登记拆除()
            if 树 is not None:
                树.拆除()
        if 重启会话号 is not None:
            启动器.重启进程(重启会话号)

    @staticmethod
    def 重启参数(会话号:object)->list:
        '重放原启动命令行，去掉旧的恢复号后接上当前会话'
        原=list(sys.orig_argv)
        切点=原.index('tui')+1 if 'tui' in 原 else len(原)
        头=原[:切点]
        尾=[]
        下标=切点
        while 下标<len(原):
            if 原[下标]=='--resume':
                下标+=2
                continue
            尾.append(原[下标])
            下标+=1
        if 'tui' not in 原:
            尾=['tui']+尾
        return 头+尾+['--resume',str(会话号)]

    @staticmethod
    def 重启进程(会话号:object):
        '以同一命令行重跑 TUI。Windows 上新进程接管控制台，旧进程等它退出后交回退出码'
        命令=[sys.executable]+启动器.重启参数(会话号)[1:]
        sys.stdout.flush()
        sys.stderr.flush()
        if sys.platform=='win32':
            raise SystemExit(subprocess.call(命令))
        os.execv(sys.executable,命令)

    @staticmethod
    def 恢复会话(树:object,会话号:str,选项:模型选项)->object:
        '按持久会话恢复一只智能体'
        查询=树.取服务('sessionQuery')
        if 查询 is None:
            raise TUI应用错误('这棵树没有 sessionQuery 服务，无法恢复会话')
        会话头=查询.读取会话(会话号).会话头
        if 'cwd' not in 会话头 or 会话头['cwd'] is None:
            raise TUI应用错误(f'会话 {会话号} 没有记住工作目录')
        句柄=树.开始().获取服务('agents',False).恢复({
            'resumeSessionId':会话号,
            'agentOptions':选项.成字典(),
            'setup':应用会话面.空设置,
        })
        return 句柄.智能体

    @staticmethod
    def 挂提问提供方(树:object,应用对象:object)->object:
        '把终端提问提供方登记进 userQuestions，交回拆除器'
        服务=树.取服务('userQuestions')
        if 服务 is None:
            return None
        return 服务.登记提供方(终端提问提供方(应用对象.收件箱,应用对象.会话标题))

