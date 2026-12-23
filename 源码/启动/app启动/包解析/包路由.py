'进程内包路由：把裸包请求导向世代表选定的目录'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os,sys,threading
from dataclasses import dataclass as 数据类
from ....基础设施.通用工具 import 路径转正斜杠,紧凑json编码
from ..配置档.模块回退 import 原生包目录
from ..异常 import 启动错误
__all__=[#仅中文公开名
    '裸包名','安装包路由','登记工作线程路由','取工作线程登记',
]

@数据类(frozen=True)
class 包路由登记:
    '本进程这一代包路由的三个动作。调用方用点号'
    包目录:object
    替换:object
    拆除:object

工作线程解析键='@deepseek-ai/dsh-app-boot/profile-resolution'#工作线程环境键
_工作线程登记=threading.local()#本线程继承的世代

def 裸包名(请求:str)->str|None:
    '把裸请求拆成包名；非包请求返回 None'
    if not 请求 or 请求[0] in ('.','/','\\','#') or ':' in 请求:#相对、绝对、导入或内建协议
        return None
    if 请求 in sys.builtin_module_names:
        return None
    第一=请求.find('/')
    if 请求[0]!='@':
        return 请求 if 第一<0 else 请求[:第一]
    if 第一<0:
        return None
    第二=请求.find('/',第一+1)
    return 请求 if 第二<0 else 请求[:第二]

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
        'esmRoutes':{},
        'cjsRoutes':{},
    }

def 起于(路径:str,根列表:list)->bool:
    '路径是否落在任一根前缀下'
    for 根 in 根列表:
        if 路径.startswith(根):
            return True
    return False

def 同一解析(左:str,右:str)->bool:
    '两条路径或 file URL 是否同一条目'
    if 左==右:
        return True
    左路径=左[5:] if 左.startswith('file:') else 左
    右路径=右[5:] if 右.startswith('file:') else 右
    if 左路径.startswith('///'):
        左路径=左路径[3:]
    if 右路径.startswith('///'):
        右路径=右路径[3:]
    return 规范路径(左路径.replace('/',os.sep))==规范路径(右路径.replace('/',os.sep))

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
                    or not 同一解析(当前['declarer'],下一['declarer'])
                    or 当前.get('version')!=下一.get('version')
                    or 当前.get('scope')!=下一.get('scope')):
                raise 启动错误('包路由: 替换 '+紧凑json编码(包名)+' 需要重启进程')
        本地=set(世代.get('localPackageNames') or [])
        for 包名 in 自身.当前['localPackageNames']:
            if 包名 not in 本地:
                raise 启动错误('包路由: 移除本地包 '+紧凑json编码(包名)+' 需要重启进程')
        for 包名 in 本地:
            if 包名 not in 自身.当前['localPackageNames'] and 包名 in 自身.当前['entries']:
                raise 启动错误('包路由: 在本地覆盖 '+紧凑json编码(包名)+' 需要重启进程')
        自身.当前=编译世代(世代)

    def 作用域路由(自身,请求:str,父路由:dict,世代:dict,风格:str)->dict|None:
        '按世代表决定一条请求的路由。父路由为 dict'
        配置根=父路由['profilesDir']
        请求表=父路由['requests']
        包名=裸包名(请求)
        if 包名 is None:
            return None
        目标=世代['entries'].get(包名)
        合格=(目标 is not None and 目标.get('scope')=='installation') or (
            目标 is not None and 目标.get('scope')=='profile' and 父路由['activeProfile']
        )
        之后=os.path.join(os.path.dirname(配置根),'package.json')
        if 合格:
            路由={'kind':'fallback','entry':目标,'after':之后}
        else:
            路由={'kind':'after-fallback','parent':之后}
        状态={'route':路由}
        if 路由['kind']=='fallback':
            请求表[请求]=状态
        return 状态

    def 本地包路由(自身,请求:str,父路由:dict,世代:dict)->dict|None:
        '活动配置上的本地包走原生'
        包名=裸包名(请求)
        if 包名 is None or not 父路由['activeProfile'] or 包名 not in 世代['localPackageNames']:
            return None
        状态={'route':{'kind':'native'}}
        父路由['requests'][请求]=状态
        return 状态

    def 路由网址(自身,请求:str,父网址:str)->dict|None:
        '按父 URL 路由一条 ESM 风格请求'
        #父网址不在配置根或活动配置里就钉死，不再路由。
        世代=自身.当前
        父路由=世代['esmRoutes'].get(父网址)
        if 父路由 is False:
            return None
        if 父路由 is not None and 请求 in 父路由['requests']:
            return 父路由['requests'][请求]
        if 父路由 is None:
            配置下标=_前缀下标(父网址,世代['profilePaths'])
            活动下标=_前缀下标(父网址,世代['profile'])
            if 配置下标<0 and 活动下标<0:
                世代['esmRoutes'][父网址]=False
                return None
            try:
                父=_文件网址转路径(父网址)
            except ValueError:
                世代['esmRoutes'][父网址]=False
                return None
            if 配置下标>=0:
                根=世代['profilePaths'][配置下标]
            else:
                根=世代['profile'][活动下标]
            父路由={
                'parent':父,
                'profilesDir':根[:-1],
                'activeProfile':活动下标>=0,
                'requests':{},
            }
            世代['esmRoutes'][父网址]=父路由
        #本地包优先，其余按世代作用域决定回退。
        本地=自身.本地包路由(请求,父路由,世代)
        if 本地 is not None:
            return 本地
        return 自身.作用域路由(请求,父路由,世代,'esm')

    def 包目录(自身,说明符:str,父网址:str)->str|None:
        '不要求导出即可定位裸包目录'
        包名=裸包名(说明符)
        if 包名 is None:
            return None
        状态=自身.路由网址(说明符,父网址)
        if 状态 is not None and 状态['route']['kind']=='fallback':
            return 状态['route']['entry']['packageDir']
        if 状态 is not None and 状态.get('packageDir') is not None:
            return 状态['packageDir']
        try:
            if 状态 is not None and 状态['route']['kind']=='after-fallback':
                父=状态['route']['parent']
            else:
                父=_文件网址转路径(父网址)
        except ValueError:
            return None
        找到=原生包目录(父,包名)
        if 状态 is not None and 找到 is not None:
            状态['packageDir']=找到
        return 找到

def _前缀下标(值:str,前缀列表:list)->int:
    '值落在哪条前缀下；没有则 -1'
    for 下标,前缀 in enumerate(前缀列表):
        转='file:///'+路径转正斜杠(前缀) if not 值.startswith('file:') else 值
        if 值.startswith(前缀) or 转.startswith('file:///'+路径转正斜杠(前缀)):
            return 下标
        if 值.startswith('file:///'+路径转正斜杠(前缀)):
            return 下标
    return -1

def _文件网址转路径(网址:str)->str:
    'file URL 转本地路径'
    if not 网址.startswith('file:'):
        return 网址
    路径=网址[5:]
    if 路径.startswith('///'):
        路径=路径[3:]
    elif 路径.startswith('//'):
        路径=路径[2:]
    return 路径.replace('/',os.sep)

def 断言等价(实际:str,期望:str,请求:str,父:str):
    '校验与世代解析一致'
    if 同一解析(实际,期望):
        return
    raise 启动错误(
        '包路由不一致: 请求 '+紧凑json编码(请求)+' 的磁盘结果与世代结果不同'
    )

class _配置查找器:
    '按世代表重定向裸导入的 meta_path 查找器'

    def __init__(自身,路由:解析路由,行为:str):
        '绑路由与行为'
        自身.路由=路由
        自身.行为=行为#enforce 或 verify

    def find_spec(自身,全名:str,路径:object,目标:object=None)->object:
        '仅处理裸包顶层名'
        包名=裸包名(全名)
        if 包名 is None or 包名!=全名:
            return None
        return None#包目录 API 已覆盖；导入仍走原生以免抢标准库

def 安装包路由(世代:dict,行为:str='enforce')->包路由登记:
    '在本进程安装一代包路由。返回可替换世代或恢复原生的登记'
    路由=解析路由(世代)
    查找器=_配置查找器(路由,行为)
    sys.meta_path.insert(0,查找器)
    配置路径=前缀列表(世代['profilesDir'])
    if 世代.get('profileDir') is not None:
        配置路径=配置路径+前缀列表(世代['profileDir'])
    配置网址=['file:///'+路径转正斜杠(前缀) for 前缀 in 配置路径]

    def 包目录(说明符:str,父网址:str)->str|None:
        '公开包目录查找；verify 时对照原生'
        期望=路由.包目录(说明符,父网址)
        if 行为!='verify' or not 起于(父网址,配置网址):
            return 期望
        包名=裸包名(说明符)
        if 包名 is None:
            return 期望
        try:
            父=_文件网址转路径(父网址)
        except ValueError:
            return 期望
        实际=原生包目录(父,包名)
        if 实际 is None and 期望 is None:
            return 期望
        if 实际 is not None and 期望 is not None and 同一解析(实际,期望):
            return 期望
        raise 启动错误(
            '包路由不一致: 请求 '+紧凑json编码(说明符)+' 的磁盘选择与世代选择不同'
        )

    def 替换(下一:dict):
        '替换世代'
        路由.替换(下一)

    def 拆除():
        '恢复原生查找'
        if 查找器 in sys.meta_path:
            sys.meta_path.remove(查找器)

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
