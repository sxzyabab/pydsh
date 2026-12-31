'对应 npm 包 `@deepseek-ai/node-addon-system/landlock-run` 的 Python 入口面：解析启动器路径、构建授权 argv、跑功能探测'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,platform,re,sys
lazy from dataclasses import dataclass as 数据类

启动器二进制名='landlock-run'#平台包 bin/ 下的启动器文件名
启动器失败退出=125#每次启动器级失败的退出码（约定的一部分）
部分强制报告=re.compile(r'partially enforced')#探测 stdout 上的部分强制标记

@数据类
class 文件系统授权:
    '启动器参数用的只读根和读写根。空列表与缺席一样不发对应旗标'
    只读:object=None
    读写:object=None

class Landlock入口工具:
    '解析本宿主 landlock-run 启动器路径'

    @staticmethod
    def 启动器路径(解析包清单:可调用|None=None)->str:
        """解析本宿主的 landlock-run 绝对路径。
        故意不检查是否存在；探测才是可用性信号
        """
        平台=sys.platform
        if 平台.startswith('linux'):#npm 的 os 字段把 linux 族收成 linux
            平台='linux'
        低=platform.machine().lower()
        if 低 in ('x86_64','amd64','x64'):
            架构='x64'
        elif 低 in ('aarch64','arm64'):
            架构='arm64'
        else:
            架构=低 if 低!='' else 'unknown'
        平台包='@deepseek-ai/node-addon-system-'+平台+'-'+架构
        if 解析包清单 is not None:
            try:
                清单路径=解析包清单(平台包+'/package.json')
                return os.path.join(os.path.dirname(清单路径),'bin',启动器二进制名)
            except (OSError,TypeError,ValueError,KeyError):
                #钩子抛出表示这档包解析不了
                pass
        return os.path.join(os.path.dirname(os.path.abspath(__file__)),'node_modules',平台包,'bin',启动器二进制名)
