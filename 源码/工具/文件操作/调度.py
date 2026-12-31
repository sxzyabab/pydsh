'''主调度：把一次请求分派到对应规则，并把规则装成文件系统方法集。请求与结果都是跨包 dict。
补丁在调用方进程里应用，应用与存回之间靠取文本时的版本令牌守住过期
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass
lazy from ...文件系统.文件补丁 import 补丁应用工具
lazy from ...文件系统.文件系统 import (
    补丁不匹配,文件过大,同一目标,文件系统目标,文件元数据,路径元数据,目录子项,
    写结局,编辑结局,仅新建意图,按版本替换意图,
)
lazy from .异常 import 错误分类工具
lazy from .读取 import 消息容量,路径工具,行尾工具,读取规则
lazy from .变更 import 变更规则
if 仅类型检查:
    from .读取 import 操作环境

################################ 分派 ################################

class 请求分派工具:
    '把一次请求按 op 交给读取侧或变更侧的规则。规则只读请求与机器描述，不持有模块状态'

    规则表={
        'resolve':读取规则.解析,
        'stat':读取规则.状态,
        'list':读取规则.列举,
        'lstat':读取规则.链接状态,
        'read':读取规则.读取,
        'text':读取规则.步进读取,
        'bytes':读取规则.读取字节,
        'write':变更规则.写入,
        'edit':变更规则.编辑,
        'load':变更规则.取文本,
        'store':变更规则.存文本,
        'delete':变更规则.删除,
        'move':变更规则.移动,
    }

    @staticmethod
    def 执行(请求:dict,环境:操作环境)->object:
        '''执行一次文件操作。

        环境一侧把它放到文件所在的机器上跑，因此这里既不缓存也不跨请求记住任何东西
        '''
        return 请求分派工具.规则表[请求['op']](请求,环境)

################################ 方法集 ################################

@dataclass(frozen=True)
class 操作集选项:
    '把请求装成文件系统方法时要的两次转换与三个上限'
    目标键:object
    目标路径:object
    工作目录:str|None
    路径展开:object=None
    基准上限:int=0
    文本码元上限:int|None=None

class 文件操作集:
    '''按「一次操作一个请求」的分工，把规则装成文件系统方法。

    每个方法把稳定的目标 dict 折成一条请求交给运行器，运行器在文件所在机器上执行它；
    变更不持锁，同一目标的并发写入靠版本令牌发现，而不是互斥
    '''
    def __init__(自身,运行器:可调用,选项:操作集选项):
        '记下运行器与转换。构造时不接触任何机器'
        自身.运行器=运行器
        自身.选项=选项

    def 运行(自身,请求:dict,沙箱政策:object=None)->object:
        '把一条请求交给运行器。沙箱政策随变更一起送出，读类操作不带'
        return 自身.运行器(请求,沙箱政策)

    def 展开(自身,路径:str)->str:
        '调用方给的路径先经扩展，再进请求。没有扩展时原样'
        if 自身.选项.路径展开 is None:
            return 路径
        return 自身.选项.路径展开(路径)

    def 解析(自身,路径:str,选项:object=None)->文件系统目标:
        '解析路径成稳定目标'
        工作目录=自身.选项.工作目录
        if 选项 is not None and 选项.工作目录 is not None:
            工作目录=选项.工作目录
        结果=自身.运行({'op':'resolve','path':自身.展开(路径),'cwd':工作目录})
        return 文件系统目标(自身.选项.目标键(结果['real']),结果['display'])

    def 进程路径(自身,目标:文件系统目标)->str:
        '目标在执行世界里的规范路径，可交给同一台机器上的其它能力'
        return 自身.选项.目标路径(目标)

    def 状态(自身,目标:文件系统目标)->文件元数据|None:
        '跟随链接的元数据；目标不存在时为空。跟随之后类型不会是 symlink'
        信息=自身.运行({'op':'stat','path':自身.进程路径(目标)})
        if 信息 is None:
            return None
        大小=信息['size'] if 'size' in 信息 else None
        return 文件元数据(信息['version'],信息['type'],大小)

    def 链接状态(自身,路径:str,选项:object=None)->路径元数据|None:
        '不跟随末段链接的元数据；路径不存在时为空'
        工作目录=自身.选项.工作目录
        if 选项 is not None and 选项.工作目录 is not None:
            工作目录=选项.工作目录
        信息=自身.运行({'op':'lstat','path':自身.展开(路径),'cwd':工作目录})
        if 信息 is None:
            return None
        大小=信息['size'] if 'size' in 信息 else None
        return 路径元数据(信息['version'],信息['type'],大小)

    def 读取文本(自身,目标:文件系统目标)->str:
        '整个普通文本文件。二进制与非法 UTF-8 由规则拒绝'
        return 自身.运行({'op':'read','path':自身.进程路径(目标),'display':目标.展示路径})

    def 流文本(自身,目标:文件系统目标):
        '''以已解码文本块交出整个文件。

        环境连接按整条请求往返，分块没有收益，因此整段就是一块；调用方仍按迭代器消费
        '''
        yield 自身.读取文本(目标)

    def 读取字节(自身,目标:文件系统目标,最大字节:int)->bytes:
        '按上限读取原始字节。上限由调用方给，规则不猜默认值'
        return 自身.运行({'op':'bytes','path':自身.进程路径(目标),'display':目标.展示路径,'maxBytes':最大字节})

    def 列目录(自身,目标:文件系统目标)->list:
        '按名称顺序列举直接子项。每项带已解析子目标与廉价元数据，从不读内容'
        条目表=自身.运行({'op':'list','path':自身.进程路径(目标),'display':目标.展示路径})
        结果=[]
        for 条目 in 条目表:
            类型='other' if 条目['info'] is None else 条目['info']['type']
            版本=None
            大小=None
            if 条目['info'] is not None:
                版本=条目['info']['version']
                if 条目['info']['type']=='file':
                    大小=条目['info']['size']
            结果.append(目录子项(
                条目['name'],类型,文件系统目标(自身.选项.目标键(条目['real']),条目['display']),版本,大小,
            ))
        return 结果

    def 写文本(自身,目标:文件系统目标,内容:str,期望:object=None,沙箱政策:object=None)->写结局:
        '''原子写入整文件文本。

        结果里的 after 是 LF 规范化后的新内容，与 before 同一基准，CRLF 覆盖才不会看起来每行都变了
        '''
        期望字典=None
        if type(期望) is 仅新建意图:
            期望字典={'kind':'createIfAbsent'}
        elif type(期望) is 按版本替换意图:
            期望字典={'kind':'replaceIfVersion','version':期望.版本}
        结果=自身.运行({
            'op':'write',
            'path':自身.进程路径(目标),
            'display':目标.展示路径,
            'content':内容,
            'expected':期望字典,
            'basisMaxBytes':自身.选项.基准上限,
        },沙箱政策)
        return 写结局(结果['operation'],结果['version'],结果['before'],行尾工具.规范(内容))

    def 写字节(自身,目标:文件系统目标,数据:object,期望:object=None,沙箱政策:object=None)->dict:
        '原子写入整文件字节。字节没有 diff 基准，结果只报新版本'
        结果=自身.运行({
            'op':'write',
            'path':自身.进程路径(目标),
            'display':目标.展示路径,
            'content':数据,
            'expected':None if 期望 is None else (
                {'kind':'createIfAbsent'} if type(期望) is 仅新建意图
                else {'kind':'replaceIfVersion','version':期望.版本}
            ),
            'basisMaxBytes':0,
        },沙箱政策)
        return {'operation':结果['operation'],'version':结果['version']}

    def 编辑文本(自身,目标:文件系统目标,编辑:object,期望:object=None,沙箱政策:object=None)->编辑结局:
        '原子字面量编辑。期望只带版本令牌，守卫在匹配之前生效'
        结果=自身.运行({
            'op':'edit',
            'path':自身.进程路径(目标),
            'display':目标.展示路径,
            'edit':编辑.转字典(),
            'expected':None if 期望 is None else 期望.版本,
        },沙箱政策)
        return 编辑结局(结果['version'],结果['before'],结果['after'])

    def 补丁文本(自身,目标:文件系统目标,修改块表:object,期望:object=None,沙箱政策:object=None)->编辑结局:
        '''补丁在调用方进程里应用，再按取到的版本存回。

        取文本与存文本是两条请求；两次之间目标被改过时，存文本报版本过期
        '''
        读出=自身.运行({
            'op':'load',
            'path':自身.进程路径(目标),
            'display':目标.展示路径,
            'verb':'patch',
            'expected':None if 期望 is None else 期望.版本,
        },沙箱政策)
        之后=自身.应用补丁(目标,读出['content'],修改块表)
        存储=自身.运行({
            'op':'store',
            'path':自身.进程路径(目标),
            'display':目标.展示路径,
            'verb':'patch',
            'content':之后,
            'crlf':读出['crlf'],
            'version':读出['version'],
        },沙箱政策)
        return 编辑结局(存储['version'],读出['content'],之后)

    def 应用补丁(自身,目标:文件系统目标,内容:str,修改块表:object)->str:
        '把有序修改块应用到 LF 正文。没有修改块就原样返回，失败报补丁不匹配而不是交出半截文本'
        if 修改块表 is None:
            return 内容
        结果=补丁应用工具.应用(内容,修改块表)
        if 结果.成功 is not True:
            失败=结果.失败
            raise 错误分类工具.构造(补丁不匹配,f'不能补丁「{目标.展示路径}」：补丁第 {失败.修改块行号} 行的修改块（{失败.阶段}）不匹配')
        上限=自身.选项.文本码元上限
        if 上限 is not None and 消息容量.码元数(内容)+消息容量.码元数(结果.之后)>上限:
            raise 错误分类工具.构造(文件过大,f'不能补丁「{目标.展示路径}」：结果超过环境连接能承载的大小')
        return 结果.之后

    def 删除文件(自身,目标:文件系统目标,期望:object=None,沙箱政策:object=None)->dict:
        '删除普通文件，并交出被删内容的基准（拿不到时为空）'
        结果=自身.运行({
            'op':'delete',
            'path':自身.进程路径(目标),
            'display':目标.展示路径,
            'expected':None if 期望 is None else 期望.版本,
            'basisMaxBytes':自身.选项.基准上限,
        },沙箱政策)
        return {'before':结果['before']}

    def 有限基准(自身,文本:str)->str|None:
        '基准按字节上限取舍。达到上限就不给，因为它要和 before 一起装进一条结果'
        if len(文本.encode('utf-8'))<自身.选项.基准上限:
            return 文本
        return None

    def 移动文件(自身,源目标:文件系统目标,目的地:文件系统目标,移动选项:dict,沙箱政策:object=None)->dict:
        '''把源（必要时先把修改块落到文本上）发布到目的地，再删掉源。

        源与目的地是同一目标时直接拒绝，因为删除自己的成果没有意义。
        源删除失败不撤销已发布的目的地，而是作为结果里的源失败字段交回
        '''
        if 源目标.目标键==目的地.目标键:
            raise 错误分类工具.构造(同一目标,f'不能把「{源目标.展示路径}」移动到它自己')

        # 选项里没有的期望键当作没给
        期望源=移动选项['expectedSource'] if 'expectedSource' in 移动选项 else None
        期望目的地=移动选项['expectedDestination'] if 'expectedDestination' in 移动选项 else None
        读出=自身.运行({
            'op':'load',
            'path':自身.进程路径(源目标),
            'display':源目标.展示路径,
            'verb':'move',
            'expected':None if 期望源 is None else 期望源.版本,
            'destination':{'path':自身.进程路径(目的地),'display':目的地.展示路径,'expected':期望目的地},
        },沙箱政策)
        之后=自身.应用补丁(源目标,读出['content'],移动选项['hunks'] if 'hunks' in 移动选项 else None)
        移动=自身.运行({
            'op':'move',
            'source':自身.进程路径(源目标),
            'sourceDisplay':源目标.展示路径,
            'sourceVersion':读出['version'],
            'destination':自身.进程路径(目的地),
            'destinationDisplay':目的地.展示路径,
            'content':之后,
            'crlf':读出['crlf'],
            'expected':期望目的地,
            'basisMaxBytes':自身.选项.基准上限,
        },沙箱政策)

        # 源正文单独做有限基准，目的地前后文用移动结果
        结果={
            'sourceBefore':自身.有限基准(读出['content']),
            'destination':写结局(移动['operation'],移动['version'],移动['before'],之后),
        }
        if 移动['sourceFailure'] is None:
            结果['sourceDeleted']=True
        else:
            结果['sourceDeleted']=False
            结果['sourceFailure']=移动['sourceFailure']
        return 结果
