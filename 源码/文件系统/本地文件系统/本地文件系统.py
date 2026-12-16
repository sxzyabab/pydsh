'宿主文件系统实现'
import os
import sys
import threading
from dataclasses import dataclass
from urllib.request import pathname2url
from ...依赖.schemastery import 字符串字段,数字字段
from ...基础设施.通用工具 import utf8字节数
from .. import 文件系统 as fs
from . import 文件读写
from .异常 import 本地文件系统错误

默认diff基准最大字节=10*1024*1024
最大diff基准字节=sys.maxsize
配置模式={
    'cwd':字符串字段(默认值=os.getcwd()),
    'diffBasisMaxBytes':数字字段(默认值=默认diff基准最大字节),
}

__all__=['本地文件系统','配置模式','本地文件系统错误']

@dataclass(frozen=True)
class 本地配置:
    '构造时从配置读出的工作目录和 diff 基准上限'
    工作目录:str
    diff基准最大字节:int

@dataclass
class 锁表条目:
    '一个目标键上的互斥，以及还没离开临界区的次数'
    互斥锁:object
    等待:int

def 转本地目标(目标):
    '跨包目标是 dict，进本类后转成对象，避免反复按键取值。'
    return 文件读写.本地目标(目标['targetKey'],目标['displayPath'])

def 状态字典(信息):
    '文件状态 转成服务层的 version、type、size。缺失时给 None'
    if 信息 is None:
        return None
    return {'version':信息.版本,'type':信息.类型,'size':信息.大小}

class 本地文件系统(fs.文件系统):
    '宿主后端；相对路径用 cwd，diff 上限不超过 sys.maxsize。'
    Config=配置模式
    def __init__(自身,ctx,配置):
        '读配置，校验 diff 基准上限，准备按目标键串行的锁表'
        super().__init__(ctx)
        工作目录=配置['cwd']
        上限=配置['diffBasisMaxBytes']
        if isinstance(上限,bool):
            raise 本地文件系统错误(f'fs-local：diffBasisMaxBytes 必须是不超过 {最大diff基准字节} 的正整数')
        if isinstance(上限,float) and 上限.is_integer():
            上限=int(上限)
        if not isinstance(上限,int) or 上限<=0 or 上限>最大diff基准字节:
            raise 本地文件系统错误(f'fs-local：diffBasisMaxBytes 必须是不超过 {最大diff基准字节} 的正整数')
        自身.配置=本地配置(工作目录,上限)
        自身.锁表={}
        自身.锁表锁=threading.Lock()

    def 带锁(自身,路径,操作):
        '同一路径上的操作排队执行。没有等待者时从锁表摘掉'
        with 自身.锁表锁:
            条目=自身.锁表.get(路径)
            if 条目 is None:
                条目=锁表条目(threading.Lock(),0)
                自身.锁表[路径]=条目
            条目.等待+=1
            互斥=条目.互斥锁
        互斥.acquire()
        try:
            return 操作()
        finally:
            互斥.release()
            with 自身.锁表锁:
                条目.等待-=1
                if 条目.等待==0 and 自身.锁表.get(路径) is 条目:
                    del 自身.锁表[路径]

    def 解析(自身,路径,选项=None):
        '解析路径。cwd 是调用选项。返回服务层的目标 dict'
        工作目录=选项['cwd'] if 选项 is not None and 'cwd' in 选项 else None
        if 工作目录 is None:
            工作目录=自身.配置.工作目录
        本地=文件读写.解析本地目标(工作目录,路径)
        return {'targetKey':本地.路径,'displayPath':本地.展示}

    def 进程路径(自身,目标):
        '本地后端的已解析路径可直接交给子进程'
        return str(转本地目标(目标).路径)

    def 宿主路径转进程路径(自身,宿主路径):
        '绝对宿主路径规范成进程路径。相对路径没有映射'
        if not os.path.isabs(宿主路径):
            return None
        return os.path.abspath(宿主路径)

    def 文件网址(自身,目标):
        '把进程路径编成 file URL'
        绝对=os.path.abspath(自身.进程路径(目标))
        网址路径=pathname2url(绝对)
        if 网址路径.startswith('//'):
            return 'file:'+网址路径
        return 'file://'+网址路径

    def 包含(自身,父目标,子目标):
        '子路径没有逃出父路径时为真'
        try:
            相对=os.path.relpath(自身.进程路径(子目标),自身.进程路径(父目标))
        except ValueError:#不同盘符
            return False
        if len(相对)==0 or 相对=='.':
            return True
        return 相对!='..' and not 相对.startswith('..'+os.sep) and not os.path.isabs(相对)

    def 状态(自身,目标):
        '目标不存在时为 None'
        return 状态字典(文件读写.状态(转本地目标(目标).路径))

    def 链接状态(自身,路径,选项=None):
        '不跟随末段链接。cwd 是调用选项'
        if len(路径.strip())==0:
            raise fs.路径不存在('路径必须是非空字符串')
        工作目录=选项['cwd'] if 选项 is not None and 'cwd' in 选项 else None
        if 工作目录 is None:
            工作目录=自身.配置.工作目录
        return 状态字典(文件读写.链接状态(os.path.abspath(os.path.join(工作目录,路径))))

    def 读取文本(自身,目标):
        return 文件读写.读取整文件文本(转本地目标(目标))

    def 流文本(自身,目标):
        return 文件读写.流整文件文本(转本地目标(目标))

    def 读取字节(自身,目标,最大字节):
        return 文件读写.读取整文件字节(转本地目标(目标),最大字节)

    def 读取字节范围(自身,目标,范围,信号=None):
        '读一段字节。范围由调用方校验，越过末尾时截短'
        return 文件读写.读取字节范围(转本地目标(目标),范围['offset'],范围['length'])

    def 列目录(自身,目标):
        '列举直接子项'
        结果=[]
        for 条目 in 文件读写.列目录(转本地目标(目标)):
            映射={
                'name':条目.名称,
                'type':条目.类型,
                'target':{'targetKey':条目.目标.路径,'displayPath':条目.目标.展示},
            }
            if 条目.版本 is not None:
                映射['version']=条目.版本
            if 条目.大小 is not None:
                映射['size']=条目.大小
            结果.append(映射)
        return 结果

    def 写文本(自身,目标,内容,期望=None,沙箱政策=None):
        """原子写入整文件，裸后端忽略沙箱政策。
        意图字段是 kind、version，结果字段是 operation、version、before、after。
        """
        本地=转本地目标(目标)
        def 操作():
            '在该目标的锁里写入'
            既有=文件读写.状态(本地.路径)
            if 既有 is not None and 既有.类型!='file':
                raise fs.不是普通文件(f'不能写入「{本地.展示}」：不是普通文件')
            种类=期望['kind'] if 期望 is not None and 'kind' in 期望 else None
            if 种类=='replaceIfVersion':
                if 既有 is None:
                    raise fs.版本过期(f'不能写入「{本地.展示}」：文件已不存在')
                if 既有.版本!=期望['version']:
                    raise fs.版本过期(f'不能写入「{本地.展示}」：文件在读取之后已改变')
            elif 种类=='createIfAbsent' and 既有 is not None:
                raise fs.尚未观察(f'尚未读取「{本地.展示}」，不能覆盖既有文件')
            可diff=既有 is not None and utf8字节数(内容)<自身.配置.diff基准最大字节
            之前=文件读写.为diff读取文本(本地.路径,自身.配置.diff基准最大字节) if 可diff else None
            文件读写.原子写文件(
                本地.路径,
                内容,
                既有.权限 if 既有 is not None else None,
                本地.展示 if 种类=='createIfAbsent' else None,
            )
            return {
                'operation':'update' if 既有 is not None else 'create',
                'version':自身.写后版本(本地),
                'before':之前,
                'after':文件读写.规范行尾(内容),
            }
        return 自身.带锁(本地.路径,操作)

    def 编辑文本(自身,目标,编辑,期望=None,沙箱政策=None):
        """原子字面量编辑，裸后端忽略沙箱政策。
        请求字段是 version、oldString、newString、replaceAll。
        """
        本地=转本地目标(目标)
        def 操作():
            '在该目标的锁里编辑'
            既有=文件读写.状态(本地.路径)
            if 既有 is None:
                raise fs.版本过期(f'不能编辑「{本地.展示}」：文件在读取之后已改变')
            if 既有.类型!='file':
                raise fs.不是普通文件(f'不能编辑「{本地.展示}」：不是普通文件')
            if 期望 is not None and 既有.版本!=期望['version']:
                raise fs.版本过期(f'不能编辑「{本地.展示}」：文件在读取之后已改变')
            原始=文件读写.为编辑读取(本地.路径,本地.展示)
            编后=文件读写.应用字面量编辑(
                原始.内容,
                编辑['oldString'],
                编辑['newString'],
                编辑['replaceAll'] if 'replaceAll' in 编辑 else False,
                本地.展示,
            )
            文件读写.原子写文件(本地.路径,文件读写.恢复行尾(编后,原始.行尾),既有.权限)
            return {'version':自身.写后版本(本地),'before':原始.内容,'after':编后}
        return 自身.带锁(本地.路径,操作)

    def 写后版本(自身,本地):
        '写入后取版本。探测不到时用 missing: 加路径'
        之后=文件读写.状态(本地.路径)
        return 之后.版本 if 之后 is not None else f'missing:{本地.路径}'

default=本地文件系统
