'工作区文件：只读预览、工作区目录列举，以及按目标的文件观察流'
from __future__ import annotations
import ntpath,posixpath,re
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import unquote as 百分号解码,urlparse as 解析网址
from ...依赖.schemastery import 正整数字段
from ...基础设施.通用工具 import utf8字节数
from ...依赖.cordis import 服务
from ...文件系统.文件系统 import 文件过大,不是文本,解析选项,字节窗口
from .异常 import 远程错误
from .变更 import 工作区变更供给
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...文件系统.文件系统 import 目录子项,文件元数据,文件系统目标

__all__=['工作区文件','工作区文件配置','至少整数','目录条目']

空字节=chr(0)#页里出现就视为二进制
方案模式=re.compile(r'^[a-z][a-z\d+.-]*:',re.IGNORECASE)#带方案的路径


def 至少整数(数值:object,最小:int,字段名:str)->int:
    '校验线协议给出的至少为最小值的整数'
    if isinstance(数值,bool) or not isinstance(数值,int) or 数值<最小:#布尔是 int 的子类
        raise 远程错误('gateway/bad-request',f'{字段名} 必须是至少 {最小} 的整数',{})
    return 数值


def 目录条目(子项:目录子项)->dict:
    '剥掉子目标，线路只留名字和元数据'
    条目={'name':子项.名称,'type':子项.类型}
    if 子项.大小 is not None:
        条目['size']=子项.大小
    return 条目


class 工作区文件配置:
    '一页、一整文件、一行窗和一次列举的部署上限'
    def __init__(自身):
        '四个上限都是正整数'
        自身.字段={
            'maxBytes':正整数字段(默认值=2*1024*1024,最小=1),#单页和单窗字节，含上限
            'maxFileBytes':正整数字段(默认值=32*1024*1024,最小=1),#整文件字节
            'maxLines':正整数字段(默认值=5000,最小=1),#页行数的缺省和上限
            'maxEntries':正整数字段(默认值=2000,最小=1),#目录条目上限
        }

    def 校验数据(自身,数据:dict|None=None)->dict:
        '缺的键填缺省。不是整数或超出上限就拒绝，并交回四个数字'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('workspace-files 配置必须是对象')
        结果={}
        for 键,字段 in 自身.字段.items():
            if 键 in 数据:
                值=数据[键]
            else:
                值=字段.默认值
            if isinstance(值,bool) or not isinstance(值,int) or 值<字段.最小:
                raise TypeError(键+' 必须是不超过其上限的整数')
            if 字段.最大 is not None and 值>字段.最大:
                raise TypeError(键+' 必须是不超过其上限的整数')
            结果[键]=值
        return 结果


class 工作区文件(服务):
    '经组合文件系统做宿主读取，以及工作区目录观察'
    依赖=['fs','sandboxPolicy','sessions']#文件系统、沙箱回落根、会话
    Config=工作区文件配置()#加载器先校验再构造
    name='workspace-files'#插件显示名
    def __init__(自身,上下文:上下文,配置:dict):
        '挂上 workspaceFiles'
        super().__init__(上下文,'workspaceFiles')
        自身._配置=配置
        自身._供给=工作区变更供给(上下文)

    def 读取页(自身,工作区文件作用域:dict,路径:str,范围:dict,信号:object=None)->dict:
        '读 UTF-8 文件的一页行。工作区外的文件也可以读'
        页窗=自身._解析页(范围)
        目标,信息=自身._定位文件(工作区文件作用域,路径,None)
        页=自身._切页(目标,页窗['offset'],页窗['limit'],None,路径)
        if 空字节 in 页['text']:
            raise 远程错误('workspace-file/not-text',f'{路径!r} 含 NUL 字节',{'path':路径})
        结果=自身._状态于(目标,信息)
        结果['offset']=页窗['offset']
        结果['text']=页['text']
        结果['lines']=页['lines']
        结果['eof']=页['eof']
        return 结果

    def 读取字节(自身,工作区文件作用域:dict,路径:str,选项:dict,信号:object=None)->dict:
        '读原始字节。给了 range 就读窗口，否则按整文件上限读完'
        #给了 range 就读窗口，否则按整文件上限
        if 'range' in 选项:
            窗口=自身._解析窗(选项['range'],路径)
        else:
            窗口=None
        #baseFile 时路径相对那个文件的目录
        if 'baseFile' in 选项:
            解析后的路径=自身._相对路径(工作区文件作用域,选项['baseFile'],路径,None)
        else:
            解析后的路径=路径
        目标,信息=自身._定位文件(工作区文件作用域,解析后的路径,None)
        #短于请求，或盖过已知 size，都算到末
        if 窗口 is not None:
            偏移=窗口['offset']
            长度=窗口['length']
            数据=自身.ctx.fs.读取字节范围(目标,字节窗口(偏移,长度),None)
            if 信息.大小 is None:
                到末=len(数据)<长度
            else:
                到末=偏移+len(数据)>=信息.大小
            结果=自身._状态于(目标,信息)
            结果['offset']=偏移
            结果['data']=数据
            结果['eof']=到末
            return 结果
        #超过整文件上限映射 too-large，不截断
        上限=自身._配置['maxFileBytes']
        try:
            数据=自身.ctx.fs.读取字节(目标,上限)
        except BaseException as 原因:
            if isinstance(原因,文件过大):
                raise 远程错误(
                    'workspace-file/too-large',
                    f'"{路径}" 超过 {上限} 字节的整文件上限',
                    {'path':路径,'limit':上限},
                    原因=原因,
                )
            raise#其余原样
        结果=自身._状态于(目标,信息)
        结果['offset']=0
        结果['data']=数据
        结果['eof']=True
        return 结果

    def 读取状态(自身,工作区文件作用域:dict,路径:str,信号:object=None)->dict:
        '报告普通文件的绝对路径、版本和大小，不含内容'
        目标,信息=自身._定位文件(工作区文件作用域,路径,None)
        return 自身._状态于(目标,信息)

    def 列出目录(自身,工作区文件作用域:dict,路径:str,信号:object=None)->dict:
        '列举会话工作区里一个目录的直接子项。符号链接要解析成目录才列'
        #目录，或解析后仍是目录的符号链接，且必须在工作区内
        根,工作区根,条目=自身._检视(工作区文件作用域,路径,None)
        if 条目.类型!='directory' and 条目.类型!='symlink':
            raise 远程错误(
                'workspace-file/not-directory',
                f'"{路径}" 是 {条目.类型}',
                {'path':路径,'kind':条目.类型},
            )
        目标=自身._围栏(根,工作区根,路径,None)
        if 条目.类型=='symlink':
            信息=自身.ctx.fs.状态(目标)
            if 信息 is None or 信息.类型!='directory':
                raise 远程错误(
                    'workspace-file/not-directory',
                    '"'+路径+'" 不能解析为目录',
                    {'path':路径,'kind':'symlink'},
                )
        子项列表=自身.ctx.fs.列目录(目标)
        上限=自身._配置['maxEntries']
        #用 file URI 算出工作区相对路径，条目截到上限
        根网址=自身.ctx.fs.文件网址(根)
        目标网址=自身.ctx.fs.文件网址(目标)
        根路径名=解析网址(根网址).path.rstrip('/')
        目标路径名=解析网址(目标网址).path
        if 目标路径名==根路径名:
            相对=''
        else:
            片段=目标路径名[len(根路径名)+1:]
            相对='/'.join(百分号解码(路径段) for 路径段 in 片段.split('/'))
        return {
            'path':相对,
            'entries':list(map(目录条目,子项列表[:上限])),
            'truncated':len(子项列表)>上限,
        }

    def 跟随变更(自身,工作区文件作用域:dict,路径:str,信号:object=None)->object:
        '监视一个文件，或一个目录的直接子项。目录仍限制在工作区内'
        return 自身._供给.跟随(工作区文件作用域['workspaceRoot'],路径,None)

    def _相对路径(自身,作用域:dict,基准文件:str,路径:str,信号:object=None)->str:
        '有 baseFile 时，路径必须是相对它目录的路径'
        相对=路径.replace('\\','/')
        if 相对=='' or 相对.startswith('/') or 方案模式.match(相对) is not None or 空字节 in 相对:
            raise 远程错误('gateway/bad-request','给了 baseFile 时 path 必须是相对路径',{})
        目标,_信息=自身._定位文件(作用域,基准文件,None)
        绝对=自身.ctx.fs.进程路径(目标)
        路径库=posixpath if 绝对.startswith('/') else ntpath#执行世界的路径库
        return 路径库.normpath(路径库.join(路径库.dirname(绝对),相对))

    def _解析页(自身,范围:dict)->dict:
        '补上页的缺省，并拒绝超过 maxLines 的请求'
        if 'offset' in 范围:
            偏移=至少整数(范围['offset'],1,'offset')
        else:
            偏移=1
        if 'limit' in 范围:
            限额=至少整数(范围['limit'],1,'limit')
        else:
            限额=自身._配置['maxLines']
        if 限额>自身._配置['maxLines']:
            raise 远程错误('gateway/bad-request',f'limit 至多 {自身._配置["maxLines"]}',{})
        return {'offset':偏移,'limit':限额}

    def _解析窗(自身,范围:dict,路径:str)->dict:
        '补上字节窗的缺省。超过 maxBytes 的窗口拒绝，不截短'
        if 'offset' in 范围:
            偏移=至少整数(范围['offset'],0,'offset')#可以为 0
        else:
            偏移=0
        if 'length' in 范围:
            长度=至少整数(范围['length'],1,'length')
        else:
            长度=自身._配置['maxBytes']
        if 长度>自身._配置['maxBytes']:
            raise 远程错误(
                'workspace-file/too-large',
                f'{长度} 字节的 "{路径}" 超过 {自身._配置["maxBytes"]} 字节上限',
                {'path':路径,'limit':自身._配置['maxBytes']},
            )
        return {'offset':偏移,'length':长度}

    def _检视(自身,工作区文件作用域:dict,路径:str,信号:object=None)->tuple:
        '在跟随最后一段之前，先看路径自己的种类'
        if len(路径)==0:
            raise 远程错误('gateway/bad-request','path 必填',{})
        工作区根=工作区文件作用域['workspaceRoot']
        根=自身.ctx.fs.解析(工作区根,解析选项())
        条目=自身.ctx.fs.链接状态(路径,解析选项(工作区根))#不跟随末段
        if 条目 is None:
            raise 远程错误('workspace-file/not-found',f'{路径!r} 处没有条目',{'path':路径})
        return 根,工作区根,条目

    def _围栏(自身,根:文件系统目标,工作区根:str,路径:str,信号:object=None)->文件系统目标:
        '解析路径。工作区不含它就拒绝'
        目标=自身.ctx.fs.解析(路径,解析选项(工作区根))
        if not 自身.ctx.fs.包含(根,目标):
            raise 远程错误('workspace-file/outside-workspace',f'{路径!r} 在工作区之外',{'path':路径})
        return 目标

    def _定位文件(自身,工作区文件作用域:dict,路径:str,信号:object=None)->tuple:
        '确认是普通文件，再 stat 一次拿到版本和大小。允许工作区外'
        _根,工作区根,条目=自身._检视(工作区文件作用域,路径,None)
        if 条目.类型!='file':
            raise 远程错误(
                'workspace-file/not-regular-file',
                f'"{路径}" 是 {条目.类型}',
                {'path':路径,'kind':条目.类型},
            )
        目标=自身.ctx.fs.解析(路径,解析选项(工作区根))#允许根外
        信息=自身.ctx.fs.状态(目标)
        if 信息 is None:#两次之间消失了
            raise 远程错误('workspace-file/not-found',f'{路径!r} 处没有条目',{'path':路径})
        if 信息.类型!='file':#种类变了
            raise 远程错误(
                'workspace-file/not-regular-file',
                f'"{路径}" 是 {信息.类型}',
                {'path':路径,'kind':信息.类型},
            )
        return 目标,信息

    def _状态于(自身,目标:文件系统目标,信息:文件元数据)->dict:
        '收成线路上的 stat。没有大小就不带 bytes'
        状态={'absolutePath':自身.ctx.fs.进程路径(目标),'version':信息.版本}
        if 信息.大小 is not None:
            状态['bytes']=信息.大小
        return 状态

    def _切页(自身,目标:文件系统目标,偏移:int,限额:int,信号:object,路径:str)->dict:
        '流式读文本并切出这一页。后端拒绝非 UTF-8 时改成 not-text'
        #流式切出这一页。换行也计入字节，超限不截短
        try:
            块序列=自身.ctx.fs.流文本(目标)
            末行=偏移+限额-1
            行列表=[]
            当前=''
            字节数=0
            行号=1

            def 验收(增量:int):
                '加上这段字节。超过 maxBytes 就失败，不截短'
                nonlocal 字节数
                字节数=字节数+增量
                if 字节数>自身._配置['maxBytes']:
                    raise 远程错误(
                        'workspace-file/too-large',
                        f'"{路径}" 的第 {偏移}-{末行} 行超过 {自身._配置["maxBytes"]} 字节上限',
                        {'path':路径,'limit':自身._配置['maxBytes']},
                    )

            def 完成一行():
                '收下当前行。行与行之间的换行也算一个字节'
                nonlocal 当前
                if len(行列表)>0:
                    验收(1)#换行也算
                行列表.append(当前)
                当前=''

            for 文本块 in 块序列:
                位置=0
                while 位置<len(文本块):
                    if 行号>末行:
                        return {'text':'\n'.join(行列表),'lines':len(行列表),'eof':False}
                    换行=文本块.find('\n',位置)
                    if 换行==-1:
                        片段=文本块[位置:]
                    else:
                        片段=文本块[位置:换行]
                    if 行号>=偏移:
                        验收(utf8字节数(片段))
                        当前=当前+片段
                    if 换行==-1:
                        break
                    if 行号>=偏移:
                        完成一行()
                    行号=行号+1
                    位置=换行+1
            if len(当前)>0:
                完成一行()
            return {'text':'\n'.join(行列表),'lines':len(行列表),'eof':True}
        except BaseException as 错误:
            #不是文本改成 not-text。页超限原样抛出
            if isinstance(错误,不是文本):
                raise 远程错误('workspace-file/not-text',f'{路径!r} 不是 UTF-8 文本',{'path':路径},原因=错误)
            raise


default=工作区文件
