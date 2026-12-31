'本文件对应上游 launch.ts：把公开的 SDK 启动选项解析成一次运行时子进程规格。字段名沿用上游 HarnessClientOptions'
from __future__ import annotations
lazy from .异常 import SDK启动错误#启动选项不成一次可执行进程

__all__=['运行时模块名','运行时启动','启动选项工具']#仅中文公开名

运行时模块名='pydsh'#python -m 加载的包名，与安装出来的控制台脚本同名

class 运行时启动:
    '一次运行时子进程的完整规格。解析时补全全部缺省，拉起时不再做决定'
    def __init__(自身,命令:str,参数:tuple,工作目录:str|None,环境:dict|None,环境追加:dict,描述:str,
        初始化超时毫秒:int|float,请求超时毫秒:int|float|None,关闭超时毫秒:int|float,流结束宽限毫秒:int|float,终止确认宽限毫秒:int|float):
        '工作目录与环境为 None 时，拉起处继承本进程'
        自身.命令=命令
        自身.参数=参数
        自身.工作目录=工作目录#None 表示不传 cwd，子进程继承本进程当前目录
        自身.环境=环境#None 表示读父进程环境；给了字典就整份替换，凭据策略归调用方
        自身.环境追加=环境追加#解析出的强制项，拉起时盖在整份环境之上
        自身.描述=描述#错误消息里的运行时身份，不含本机路径
        自身.初始化超时毫秒=初始化超时毫秒
        自身.请求超时毫秒=请求超时毫秒#None 表示一直等到回包，一个回合可以合法地跑很久
        自身.关闭超时毫秒=关闭超时毫秒#shutdown 交换上限
        自身.流结束宽限毫秒=流结束宽限毫秒#关标准输入后的收尾宽限
        自身.终止确认宽限毫秒=终止确认宽限毫秒#温和与强制终止后的确认宽限

class 启动选项工具:
    '从启动选项字典里读毫秒字段'

    @staticmethod
    def 取毫秒(配置:dict,配置键:str,缺省:int|float|None)->int|float|None:
        '启动选项里的正数毫秒；缺席或 None 用缺省。布尔不是数字，0 与负数拒绝'
        原始值=配置[配置键] if 配置键 in 配置 else None
        if 原始值 is None:
            return 缺省
        if isinstance(原始值,bool) or not isinstance(原始值,(int,float)) or 原始值<=0:
            raise SDK启动错误(f'启动选项 {配置键} 必须是正数毫秒')
        return 原始值
