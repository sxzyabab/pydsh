'''进程外提供方共用的界限校验、工作目录解析、诊断裁剪与跑结果结算'''
from __future__ import annotations
lazy import math,os#有限数判定与路径
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import 子智能体超时非法,子智能体目录非法,子智能体没有目录

lazy from ..类型.类型 import 子智能体能力,子智能体结果

无启动能力=子智能体能力(False,False,False,False)
诊断字节上限=4096#按 UTF-8 字节计
诊断截断后缀='\n[diagnostic truncated]'

class 计时界限工具:
    '提供方计时界限的正有限校验'
    @staticmethod
    def 断言正有限(前缀:str,名称:str,界限值:int|float):
        '断言已配置的计时界限是正有限数（它约束拆除或 shutdown 等待；零、负数或 NaN 会跳过或卡死它）'
        if isinstance(界限值,bool) or not isinstance(界限值,(int,float)) or not math.isfinite(界限值) or 界限值<=0:
            raise 子智能体超时非法(前缀+'：'+名称+' 必须是正的有限数')

class 工作目录工具:
    '子体工作目录的校验与解析'
    @staticmethod
    def 是否可进入目录(路径:str)->bool:
        'path 是否命名 harness 能进入的已存在目录。搜索权限探测要紧'
        try:#stat 与 access 都可能抛文件系统错误
            if not os.path.isdir(路径):
                return False
            if not os.access(路径,os.X_OK):
                return False
            return True
        except OSError:
            return False

    @staticmethod
    def 断言可用(前缀:str,标签:str,工作目录:str)->str:
        '断言 cwd 真能承载子体：必须是绝对路径且是已存在可进入目录'
        if not os.path.isabs(工作目录):
            raise 子智能体目录非法(前缀+'：'+标签+' 必须是绝对路径：'+工作目录)
        if not 工作目录工具.是否可进入目录(工作目录):
            raise 子智能体目录非法(前缀+'：'+标签+' 不是可访问的目录：'+工作目录)
        return 工作目录

    @staticmethod
    def 校验已配置(前缀:str,工作目录:str|None)->str|None:
        '在插件加载时一次性校验已配置的 cwd 覆盖'
        if 工作目录 is None:
            return None
        if 工作目录=='':
            raise 子智能体目录非法(前缀+'：配置的 cwd 不得为空——省略该键以继承父会话的 cwd')
        return 工作目录工具.断言可用(前缀,'config cwd',os.path.abspath(工作目录))

    @staticmethod
    def 解析子目录(前缀:str,已配置:str|None,父工作目录:str|None)->str:
        '在 start 时解析子体工作目录：已配置的部署覆盖（加载时已校验），否则用父会话的工作区 cwd'
        if 已配置 is not None:
            return 已配置
        if 父工作目录 is None:
            raise 子智能体没有目录(前缀+'：子体没有工作目录——配置 `cwd`，或从已有工作目录的父会话委托')
        return 工作目录工具.断言可用(前缀,'parent session cwd',父工作目录)

class 诊断工具:
    '提供方诊断的字节上限与规范化'
    @staticmethod
    def 限制(诊断:str)->str:
        '把提供方诊断压到字节上限，不拆开 UTF-8 序列'
        字节=诊断.encode('utf-8')
        if len(字节)<=诊断字节上限:
            return 诊断
        后缀字节=诊断截断后缀.encode('utf-8')
        前缀字节数=诊断字节上限-len(后缀字节)
        while 前缀字节数>0 and (字节[前缀字节数]&0b11000000)==0b10000000:#落在续字节上就回退
            前缀字节数-=1
        return 字节[:前缀字节数].decode('utf-8')+诊断截断后缀

    @staticmethod
    def 规范化(结果:子智能体结果|dict)->子智能体结果:
        '提供方返回的诊断走同一字节上限'
        if type(结果) is dict:
            结果=子智能体结果.从原始(结果)
        if 结果.诊断 is None:
            return 结果
        return 子智能体结果(结果.输出,结果.停止原因,诊断工具.限制(结果.诊断))

class 跑结果工具:
    '按缝约定结算进程外跑结果并发布跑句柄'
    @staticmethod
    def 结算(零件:dict)->子智能体结果:
        '只返回值，不抛出尝试失败'
        try:
            结局=零件['attempt']()
            if type(结局) is dict:
                结局=子智能体结果.从原始(结局)
            return 诊断工具.规范化(结局)
        except Exception as 错误:
            try:#诊断槽不得改变跑结果
                if 'onError' in 零件 and 零件['onError'] is not None:
                    零件['onError'](错误,'error')
            except Exception:
                pass
            收集=None
            if 'collectDiagnostic' in 零件 and 零件['collectDiagnostic'] is not None:
                收集=零件['collectDiagnostic']()
            输出=零件['collectOutput']()
            诊断=None if 收集 is None else 诊断工具.限制(收集)
            return 子智能体结果(tuple(输出) if 输出 is not None else (),'error',None,诊断)

    @staticmethod
    def 发布句柄(零件:dict)->子进程运行句柄实例:
        '为进程外子体发布缝跑句柄。销毁() 幂等（一份记忆化拆除）'
        拆除结果=None
        def 拆除()->object:
            '启动后端拆除；已启动则复用同一次结果'
            nonlocal 拆除结果
            if 拆除结果 is not None:
                return 拆除结果
            拆除结果=零件['teardown']()
            return 拆除结果
        return 子进程运行句柄实例(零件['id'],零件['result'],拆除)

class 子进程运行句柄实例:
    '协议字段 id/result 对齐上游 SubagentRun'
    def __init__(自身,标识:object,结果:object,拆除:可调用):
        '记下身份、永不拒绝的结果，以及幂等拆除闭包'
        自身.标识=标识
        自身.id=标识
        自身.result=结果
        自身._拆除=拆除

    def 销毁(自身)->object:
        '第一次拆除阻塞到结束；重复调用返回同一次结果'
        return 自身._拆除()

