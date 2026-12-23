'''写入侧全部规则：私有暂存目录里的原子发布、文件移除，以及六种变更——整文件写、字面量编辑、取文本、存文本、删除、移动。
每次变更先取元数据，用版本令牌守住过期，再经 发布工具 落盘
'''
from __future__ import annotations
import os,secrets,shutil,stat
from ...基础设施.通用工具 import 新建私有目录
from ...文件系统.文件系统 import (
    权限不足,沙箱拒绝,读写失败,不是普通文件,尚未观察,同一目标,失败码表,
)
from .异常 import 错误分类工具,文件操作错误
from .读取 import (
    消息容量,
    元数据工具,
    文本工具,
    行尾工具,
    操作环境,
)

################################ 暂存与发布 ################################

class 发布工具:
    '同目录私有暂存目录里的独占创建、同步与提交'

    @staticmethod
    def 暂存目录名(路径:str)->str:
        '目标同目录下的私有暂存目录名。进程号加随机后缀，两个写者不会暂存进同一个目录'
        return f'.{os.path.basename(路径)}.{os.getpid()}.{secrets.token_hex(8)}.tmpdir'

    @staticmethod
    def 写临时文件(临时路径:str,内容:object):
        '以独占创建写临时文件并同步落盘。文本按 UTF-8，字节原样'
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
        描述符=os.open(临时路径,标志,0o600)
        try:
            os.chmod(临时路径,0o600)#open 的权限位会被 umask 削减，这里设成精确值，暂存内容对同组与其他用户都不可读
            数据=内容.encode('utf-8') if isinstance(内容,str) else bytes(内容)
            已写字节=0
            while 已写字节<len(数据):
                已写字节+=os.write(描述符,数据[已写字节:])
            os.fsync(描述符)
        finally:
            os.close(描述符)

    @staticmethod
    def 受守卫创建失败(错误:object,路径:str,展示:str):
        '''链接发布因目标已存在而失败时，判断该报哪个错误。

        目标现在是普通文件 → 调用方没读过就要覆盖，报 NOT_OBSERVED。
        目标是别的类型（目录、设备等）→ 报 NOT_REGULAR_FILE。
        目标已消失且链接也不是 EEXIST → 是链接本身不支持或别的失败，按 IO 报。
        链接错误的 errno 随平台与文件系统变化，因此以目标条目本身区分碰撞与不支持链接
        '''
        try:
            既有=os.lstat(路径)
        except OSError as 元数据错误:
            if not 错误分类工具.是否缺失(元数据错误):
                raise 错误分类工具.构造(读写失败,f'不能写入「{展示}」：{错误分类工具.描述(元数据错误)}',元数据错误)
            既有=None
        if 既有 is not None and not stat.S_ISREG(既有.st_mode):
            raise 错误分类工具.构造(不是普通文件,f'不能写入「{展示}」：不是普通文件',错误)
        if 既有 is not None or isinstance(错误,FileExistsError):
            raise 错误分类工具.构造(尚未观察,f'尚未读取「{展示}」，不能覆盖既有文件',错误)
        raise 错误分类工具.构造(读写失败,f'不能写入「{展示}」：{错误分类工具.描述(错误)}',错误)

    @staticmethod
    def 提交(临时路径:str,路径:str,展示:str,权限:int|None,创建若不存:bool):
        '把已经写好的临时文件提交到目标：按需设权限，再改名或对受守卫的创建改用硬链接'
        if 权限 is not None:
            os.chmod(临时路径,权限)#改名之前设好权限，新 inode 带着目标权限一次性出现
        if not 创建若不存:
            os.replace(临时路径,路径)
            return
        try:
            os.link(临时路径,路径)
        except OSError as 链接错误:
            发布工具.受守卫创建失败(链接错误,路径,展示)

    @staticmethod
    def 发布(路径:str,展示:str,内容:object,权限:int|None,创建若不存:bool):
        '''把内容原子地发布到路径。

        先在同目录的私有暂存目录里建临时文件、写入、同步，再提交给目标。
        读者因此永远看到完整的旧文件或完整的新文件；目标提交之后，暂存残留清不掉也不能把这次写入变成失败
        '''
        目录=os.path.dirname(路径)
        暂存目录=os.path.join(目录,发布工具.暂存目录名(路径))
        临时路径=os.path.join(暂存目录,os.path.basename(路径)+'.tmp')
        try:
            os.makedirs(目录,exist_ok=True)
            新建私有目录(暂存目录)
            os.chmod(暂存目录,0o700)#umask 之后仍要是只有本用户能进的目录；Windows 上 chmod 只清只读位
            发布工具.写临时文件(临时路径,内容)
            发布工具.提交(临时路径,路径,展示,权限,创建若不存)
        except (OSError,文件操作错误) as 错误:
            失败=错误 if isinstance(错误,文件操作错误) else 错误分类工具.写入失败(展示,错误)
            try:
                shutil.rmtree(暂存目录)
            except FileNotFoundError:
                raise 失败#暂存目录都没建成，那失败就是它本身
            except OSError as 清理错误:
                raise 错误分类工具.构造(读写失败,f'不能写入「{展示}」：{错误分类工具.描述(失败)}，且临时文件清理失败（{错误分类工具.描述(清理错误)}）',失败)
            raise 失败
        try:
            shutil.rmtree(暂存目录)
        except FileNotFoundError:
            return#改名已经把暂存内容搬走，Windows 上目录本身也一并消失
        except OSError:
            return#目标已提交；私有暂存残留是可清理的垃圾，不能反转一次成功的写入

    @staticmethod
    def 移除文件(路径:str,展示:str)->object|None:
        '''删掉一个文件。

        成功时为空；失败时交出异常，因为移动要把源的删除失败当成结果报告而不是抛出
        '''
        try:
            os.unlink(路径)
            return None
        except 沙箱拒绝 as 错误:
            return 错误分类工具.构造(沙箱拒绝,错误分类工具.描述(错误),错误)
        except OSError as 错误:
            if 错误分类工具.是否权限(错误):
                return 错误分类工具.构造(权限不足,f'不能删除「{展示}」：{错误分类工具.描述(错误)}',错误)
            return 错误分类工具.构造(读写失败,f'不能删除「{展示}」：{错误分类工具.描述(错误)}',错误)

################################ 变更操作 ################################

class 变更规则:
    '写入侧六种变更：写、编辑、取文本、存文本、删除、移动'

    @staticmethod
    def 写入(请求:dict,环境:操作环境)->dict:
        '''整文件写入文本或字节。

        先按写意图校验目标，再原子发布。基准只在新内容是可读文本、按字节小于上限时取，
        因为基准是可选的上下文，给不出就交空
        '''
        路径=请求['path']
        展示=请求['display']
        内容=请求['content']
        期望=请求['expected'] if 'expected' in 请求 else None
        基准上限=请求['basisMaxBytes']
        既有=元数据工具.校验写目标(路径,展示,期望)
        可给基准=既有 is not None and isinstance(内容,str) and len(内容.encode('utf-8'))<基准上限
        之前=文本工具.读取差异基准(路径,基准上限) if 可给基准 else None#发布之前取，发布之后同一路径已是新内容
        权限=None if 既有 is None else 既有.权限
        发布工具.发布(路径,展示,内容,权限,期望 is not None and 期望['kind']=='createIfAbsent')
        return {'operation':'update' if 既有 is not None else 'create','version':元数据工具.写后版本(路径,展示),'before':之前}

    @staticmethod
    def 编辑(请求:dict,环境:操作环境)->dict:
        '''字面量编辑。

        版本守卫在匹配之前，所以基于旧内容的编辑报告版本过期，而不是报告找不到字面量。
        写回按文件原有行尾，权限沿用原文件
        '''
        路径=请求['path']
        展示=请求['display']
        期望=请求['expected'] if 'expected' in 请求 else None
        既有=元数据工具.要求普通文件(路径,展示,'编辑',期望)
        容量=消息容量(环境.限制)
        容量.要求容纳(既有.字节数,'编辑',展示)
        读出=文本工具.为编辑读取(路径,展示)
        之后=文本工具.应用字面量编辑(读出.正文,请求['edit'],展示)
        容量.要求容纳(容量.码元数(读出.正文)+容量.码元数(之后),'编辑',展示)
        发布工具.发布(路径,展示,行尾工具.恢复(之后,读出.用CRLF),既有.权限,False)
        return {'version':元数据工具.写后版本(路径,展示),'before':读出.正文,'after':之后}

    @staticmethod
    def 取文本(请求:dict,环境:操作环境)->dict:
        '''取一个文件的文本，供调用方在进程内应用补丁之后再存回。

        同时校验移动目的地：目的地是否可写在源被读取之前就确定，避免读完源才发现目的地不可写
        '''
        路径=请求['path']
        展示=请求['display']
        动词=请求['verb']
        期望=请求['expected'] if 'expected' in 请求 else None
        既有=元数据工具.要求普通文件(路径,展示,动词,期望)
        目的地=请求['destination'] if 'destination' in 请求 else None
        if 目的地 is not None:
            元数据工具.校验写目标(目的地['path'],目的地['display'],目的地['expected'])
        消息容量(环境.限制).要求容纳(既有.字节数,动词,展示)
        读出=文本工具.为编辑读取(路径,展示)
        return {'content':读出.正文,'crlf':读出.用CRLF,'version':既有.版本}

    @staticmethod
    def 存文本(请求:dict,环境:操作环境)->dict:
        '把调用方改好的文本按取文本时记下的版本存回。目标在取文本之后变过就报版本过期'
        路径=请求['path']
        展示=请求['display']
        既有=元数据工具.要求普通文件(路径,展示,请求['verb'],请求['version'])
        发布工具.发布(路径,展示,行尾工具.恢复(请求['content'],请求['crlf']),既有.权限,False)
        return {'version':元数据工具.写后版本(路径,展示)}

    @staticmethod
    def 删除(请求:dict,环境:操作环境)->dict:
        '删除一个普通文件。删除前尽力取一份基准，供调用方展示被删内容'
        路径=请求['path']
        展示=请求['display']
        期望=请求['expected'] if 'expected' in 请求 else None
        元数据工具.要求普通文件(路径,展示,'删除',期望)
        之前=文本工具.读取差异基准(路径,请求['basisMaxBytes'])
        失败=发布工具.移除文件(路径,展示)
        if 失败 is not None:
            raise 失败
        return {'before':之前}

    @staticmethod
    def 移动(请求:dict,环境:操作环境)->dict:
        '''把源的内容（调用方可能已补丁过）发布到目的地，再删掉源。

        源的删除权限在发布之前检查，被拒绝的源不会留下副本。
        目的地发布之后，即使源删除失败也把这次移动当已完成报告，因为目的地已经是权威内容；
        删除失败作为结果里的源失败字段交回，而不是抛出让调用方以为什么都没发生
        '''
        源路径=请求['source']
        源展示=请求['sourceDisplay']
        目的地=请求['destination']
        目的地展示=请求['destinationDisplay']
        期望=请求['expected'] if 'expected' in 请求 else None
        基准上限=请求['basisMaxBytes']
        if 源路径==目的地:
            raise 错误分类工具.构造(同一目标,f'不能把「{源展示}」移动到它自己')
        源状态=元数据工具.要求普通文件(源路径,源展示,'移动',请求['sourceVersion'])
        if 环境.沙箱 is not None and not 环境.沙箱.可写(源路径):
            raise 错误分类工具.构造(沙箱拒绝,f'不能移动「{源展示}」：{环境.沙箱.模式}模式下不允许访问这个文件')
        既有=元数据工具.校验写目标(目的地,目的地展示,期望)
        存储正文=行尾工具.恢复(请求['content'],请求['crlf'])
        可给基准=既有 is not None and len(存储正文.encode('utf-8'))<基准上限
        基准=文本工具.读取差异基准(目的地,基准上限) if 可给基准 else None#发布之前取，发布之后同一路径已是新内容
        发布工具.发布(目的地,目的地展示,存储正文,源状态.权限,期望 is not None and 期望['kind']=='createIfAbsent')
        失败=发布工具.移除文件(源路径,源展示)
        return {
            'operation':'update' if 既有 is not None else 'create',
            'version':元数据工具.写后版本(目的地,目的地展示),
            'before':基准,
            'sourceFailure':None if 失败 is None else {'code':失败码表.取失败码(失败),'message':str(失败)},
        }
