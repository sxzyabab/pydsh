'''文件系统失败。按调用方的处置分类，不按出错的语句分类。

处置相同的合并成一个类，差异写在消息里。码不在这里：码是工具结果、
HTTP 与 SSH 错误帧的身份，由那些边界从这些类型映射产生。
语义能用内置异常表达的就继承内置异常，调用方既能抓具体类，也能按
FileNotFoundError、PermissionError、ValueError、OSError 一口兜住'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '文件系统错误','路径不存在','不是目录','不是普通文件','不是文本','文件过大',
    '权限不足','沙箱拒绝','读写失败','版本过期','尚未观察','编辑未找到','编辑不唯一',
    '已中止','补丁不匹配','同一目标','已经存在','失败码表',
]

class 文件系统错误(Exception):
    '文件系统失败的基类。调用方用它把文件系统失败与别处失败分开'

class 路径不存在(文件系统错误,FileNotFoundError):
    '路径不存在。调用方把这次失败当成确认没有，而不是暂时读不到'

class 不是目录(文件系统错误,NotADirectoryError):
    '点名的路径不是目录。发现技能时与路径不存在一样跳过，HTTP 则另算'

class 不是普通文件(文件系统错误,IsADirectoryError):
    '路径不能当普通文件读写'

class 不是文本(文件系统错误,ValueError):
    '内容不是可接受的文本。调用方应跳过，或改成非文本失败，不要当成缺失'

class 文件过大(文件系统错误):
    '超过字节上限。调用方应缩小范围或放弃这次读取，不要当成别的失败'

class 权限不足(文件系统错误,PermissionError):
    '操作系统拒绝了这次访问'

class 沙箱拒绝(文件系统错误):
    '策略不允许这次访问。调用方应改提示，不要换一种方式重试同一路径'

class 读写失败(文件系统错误,OSError):
    '系统调用失败。不是缺文件，也不是权限或策略拒绝'

class 版本过期(文件系统错误):
    '文件在读取之后变了或消失。调用方应先重读再决定'

class 尚未观察(文件系统错误):
    '还没读过这个文件，不能覆盖。调用方应先读再试'

class 编辑未找到(文件系统错误,ValueError):
    '要替换的文本没有出现。调用方应改查找串'

class 编辑不唯一(文件系统错误,ValueError):
    '要替换的文本出现了多处。调用方应写得更具体，或要求全部替换'

class 已中止(文件系统错误):
    '操作被取消。调用方不应把这次结果当成成功'

class 补丁不匹配(文件系统错误,ValueError):
    '补丁的修改块对不上当前正文。调用方应重读后再打补丁'

class 同一目标(文件系统错误,ValueError):
    '源和目的地是同一个路径。调用方应另选目的地'

class 已经存在(文件系统错误,FileExistsError):
    '目标已经存在，这次创建不能覆盖'

################################ 边界身份 ################################

@数据类(frozen=True)
class 失败码条目:
    '''一种失败在边界上的稳定身份。

    失败类型是进程内的处置种类，稳定码是工具结果与错误帧上的名字。
    一个类型一个码，表内顺序无关：这些类互不继承，按类型判定谁都不吃亏
    '''
    失败类型:type
    稳定码:str

    def 是否这种失败(自身,错误:Exception)->bool:
        '按处置种类判定。子类也算，登记的是处置而不是精确类'
        return isinstance(错误,自身.失败类型)

    def 是否这个码(自身,码:str)->bool:
        '按线上的稳定码判定'
        return 自身.稳定码==码

class 失败码表:
    '失败类型与线上稳定码的对照表。码只在边界由这里产生和收回'
    条目=(
        失败码条目(路径不存在,'FS_NOT_FOUND'),
        失败码条目(不是目录,'FS_NOT_DIRECTORY'),
        失败码条目(不是文本,'FS_NOT_TEXT'),
        失败码条目(不是普通文件,'FS_NOT_REGULAR_FILE'),
        失败码条目(文件过大,'FS_TOO_LARGE'),
        失败码条目(权限不足,'FS_PERMISSION_DENIED'),
        失败码条目(沙箱拒绝,'FS_SANDBOX_DENIED'),
        失败码条目(读写失败,'FS_IO_ERROR'),
        失败码条目(版本过期,'FS_STALE_VERSION'),
        失败码条目(尚未观察,'FS_NOT_OBSERVED'),
        失败码条目(编辑不唯一,'FS_AMBIGUOUS_EDIT'),
        失败码条目(编辑未找到,'FS_EDIT_NOT_FOUND'),
        失败码条目(已中止,'FS_ABORTED'),
        失败码条目(补丁不匹配,'FS_PATCH_MISMATCH'),
        失败码条目(同一目标,'FS_SAME_TARGET'),
        失败码条目(已经存在,'FS_ALREADY_EXISTS'),
    )

    @classmethod
    def 取失败码(类,错误:Exception)->str:
        '''把文件系统失败映射成工具结果和错误帧里的稳定码。

        未登记的类型当场 KeyError：新增失败种类必须同时决定它的线上身份'''
        for 条目 in 类.条目:
            if 条目.是否这种失败(错误):
                return 条目.稳定码
        raise KeyError(f'文件系统：失败类型「{type(错误).__name__}」没有登记边界码')

    @classmethod
    def 按码取类型(类,码:str)->type|None:
        '线协议上的 FS_* 码收成领域类型。表外的码给 None，由边界自己决定怎么落'
        for 条目 in 类.条目:
            if 条目.是否这个码(码):
                return 条目.失败类型
        return None
