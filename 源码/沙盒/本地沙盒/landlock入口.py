'对应 npm 包 `@deepseek-ai/node-addon-system/landlock-run` 的 Python 入口面：解析启动器路径、构建授权 argv、跑功能探测'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os,platform,re,subprocess,sys
from dataclasses import dataclass as 数据类

启动器二进制名='landlock-run'#平台包 bin/ 下的启动器文件名
启动器失败退出=125#每次启动器级失败的退出码（约定的一部分）
部分强制报告=re.compile(r'partially enforced')#探测 stdout 上的部分强制标记

def 机器架构()->str:
    '把 platform.machine 收成 npm cpu 词表（x64 / arm64）'
    低=platform.machine().lower()
    if 低 in ('x86_64','amd64','x64'):
        return 'x64'
    if 低 in ('aarch64','arm64'):
        return 'arm64'
    return 低 if 低!='' else 'unknown'

def 启动器路径(解析包清单:可调用|None=None)->str:
    """解析本宿主的 landlock-run 绝对路径。
    故意不检查是否存在；探测才是可用性信号
    """
    平台=sys.platform
    if 平台.startswith('linux'):#npm 的 os 字段把 linux 族收成 linux
        平台='linux'
    平台包='@deepseek-ai/node-addon-system-'+平台+'-'+机器架构()
    if 解析包清单 is not None:
        try:
            清单路径=解析包清单(平台包+'/package.json')
            return os.path.join(os.path.dirname(清单路径),'bin',启动器二进制名)
        except (OSError,TypeError,ValueError,KeyError):
            #钩子抛出表示这档包解析不了
            pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),'node_modules',平台包,'bin',启动器二进制名)

@数据类
class 文件系统授权:
    '启动器参数用的只读根和读写根。空列表与缺席一样不发对应旗标'
    只读:object=None
    读写:object=None

def 授权参数(授权:文件系统授权)->list:
    '为一组文件系统授权构建启动器参数（`--` 分隔符之前）'
    参数=[]
    只读路径列表=[] if 授权.只读 is None else 授权.只读
    读写路径列表=[] if 授权.读写 is None else 授权.读写
    for 根 in 只读路径列表:
        参数.extend(['--ro',根])
    for 根 in 读写路径列表:
        参数.extend(['--rw',根])
    return 参数

def 探测(启动器:str|None=None,超时毫秒:int=2000)->str:
    '跑 `landlock-run --probe`。仅内核真正强制时退出 0，返回 full、partial 或 unusable'
    if 启动器 is None:
        启动器=启动器路径()
    try:
        结果=subprocess.run(
            [启动器,'--probe'],
            timeout=(超时毫秒/1000.0) if 超时毫秒 else None,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
        )
    except (FileNotFoundError,PermissionError,subprocess.TimeoutExpired,OSError):
        return 'unusable'
    if 结果.returncode!=0:
        return 'unusable'
    输出=结果.stdout if 结果.stdout is not None else ''
    if 部分强制报告.search(输出):
        return 'partial'
    return 'full'
