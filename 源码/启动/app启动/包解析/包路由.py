'进程内包路由：把裸模块请求导向世代表选定的目录'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,sys,threading
lazy from dataclasses import dataclass as 数据类
lazy from ....基础设施.通用工具 import 路径转正斜杠,紧凑json编码
lazy from ..配置档.模块回退 import 原生包目录,模块所属发行版
lazy from ..异常 import 启动错误
__all__=[#仅中文公开名
    '裸包名','安装包路由','登记工作线程路由','取工作线程登记',
]

@数据类(frozen=True)
class 包路由登记:
    '本进程这一代包路由的三个动作。调用方用点号'
    包目录:object
    替换:object
    拆除:object

工作线程解析键='pydsh-app-boot/profile-resolution'#工作线程环境键
_工作线程登记=threading.local()#本线程继承的世代

def 裸包名(请求:str)->str|None:
    '把裸请求拆成顶层模块名；相对、绝对与内建请求返回 None'
    if not 请求 or 请求[0] in ('.','/','\\','#'):
        return None
    if ':' in 请求:
        return None
    首段=请求.split('.')[0]
    if 首段 in sys.builtin_module_names or 首段 in sys.stdlib_module_names:
        return None
    return 首段

def 规范路径(路径:str)->str:
    '能解析则走真实路径，否则收成绝对路径'
    try:
        return os.path.realpath(路径)
    except OSError:#世代可能在目录物化前命名作用域
        return os.path.abspath(路径)

def 前缀列表(路径:str)->list:
    '配置路径与规范路径各一条带分隔符的前缀'
    配置=os.path.abspath(路径)+os.sep
    规范=规范路径(路径)+os.sep
    return [配置] if 规范==配置 else [配置,规范]

def 编译世代(世代:dict)->dict:
    '把不可变世代表编译成带缓存的查找结构。世代为 dict'
    配置路径=前缀列表(世代['profilesDir'])
    活动=前缀列表(世代['profileDir']) if 世代.get('profileDir') is not None else []
    条目={}
    for 条目项 in 世代['entries']:
        条目[条目项['name']]=条目项
    return {
        'entries':条目,
        'profilesDir':世代['profilesDir'],
        'profileDir':世代.get('profileDir'),
        'profilePaths':配置路径,
        'profile':活动,
        'localPackageNames':set(世代.get('localPackageNames') or []),
        'searchDirs':list(世代.get('searchDirs') or []),
        'requests':{},
    }

def 起于(路径:str,根列表:list)->bool:
    '路径是否落在任一根前缀下'
    for 根 in 根列表:
        if 路径.startswith(根):
            return True
    return False

def 同一解析(左:str,右:str)->bool:
    '两条路径是否同一条目'
    return 规范路径(左)==规范路径(右)

class 解析路由:
    '指向不可变世代数据的可变指针'

    def __init__(自身,世代:dict):
        '编译初代'
        自身.当前=编译世代(世代)

    def 替换(自身,世代:dict):
        '原子发布加性包表；作用域或已有映射变化则抛'
        条目={}
        for 条目项 in 世代['entries']:
            条目[条目项['name']]=条目项
        if 世代['profilesDir']!=自身.当前['profilesDir'] or 世代.get('profileDir')!=自身.当前['profileDir']:
            raise 启动错误('包路由: 一代不能改变其配置档作用域')
        for 包名,当前 in 自身.当前['entries'].items():
            下一=条目.get(包名)
            if (下一 is None or not 同一解析(当前['packageDir'],下一['packageDir'])
                    or 当前.get('version')!=下一.get('version')
                    or 当前.get('scope')!=下一.get('scope')):
                raise 启动错误('包路由: 替换 '+紧凑json编码(包名)+' 需要重启进程')
        本地=set(世代.get('localPackageNames') or [])
        for 包名 in 自身.当前['localPackageNames']:
            if 包名 not in 本地:
                raise 启动错误('包路由: 移除本地包 '+紧凑json编码(包名)+' 需要重启进程')
        自身.当前=编译世代(世代)

    def 包目录(自身,说明符:str,父路径:str)->str|None:
        '不要求导出即可定位裸包目录。说明符是模块名，包目录是提供它的发行版目录'
        包名=裸包名(说明符)
        if 包名 is None:
            return None
        条目=自身.当前['entries'].get(包名)
        if 条目 is not None:
            return 条目['packageDir']
        顺序=自身.当前.get('searchDirs') or []
        for 模块目录 in 顺序:
            找到=模块所属发行版(包名,模块目录)
            if 找到 is not None:
                return 找到
        return 模块所属发行版(包名,父路径)

def 安装包路由(世代:dict,行为:str='enforce')->包路由登记:
    '在本进程安装一代包路由。返回可替换世代或恢复原生的登记'
    路由=解析路由(世代)
    配置路径=前缀列表(世代['profilesDir'])
    if 世代.get('profileDir') is not None:
        配置路径=配置路径+前缀列表(世代['profileDir'])
    配置网址=['file:///'+路径转正斜杠(前缀) for 前缀 in 配置路径]

    def 包目录(说明符:str,父网址:str)->str|None:
        '公开包目录查找；父网址转成本地路径再找'
        父=_文件网址转路径(父网址)
        return 路由.包目录(说明符,父)

    def 替换(下一:dict):
        '替换世代'
        路由.替换(下一)

    def 拆除():
        '本代没有装 meta_path 钩子，无需恢复'
        return None

    return 包路由登记(包目录,替换,拆除)

def 登记工作线程路由(世代:dict,行为:str='enforce')->可调用:
    '为随后创建的工作线程发布一代。返回恢复先前数据的拆除器'
    先前=getattr(_工作线程登记,'值',None)
    _工作线程登记.值={'generation':世代,'behavior':行为}
    def 恢复():
        '恢复先前'
        _工作线程登记.值=先前
    return 恢复

def 取工作线程登记()->object:
    '读取本线程继承的包路由登记'
    return getattr(_工作线程登记,'值',None)

def _文件网址转路径(网址:str)->str:
    'file URL 转本地路径；已是路径则原样'
    if not 网址.startswith('file:'):
        return 网址
    路径=网址[5:]
    if 路径.startswith('///'):
        路径=路径[3:]
    elif 路径.startswith('//'):
        路径=路径[2:]
    return 路径.replace('/',os.sep)
