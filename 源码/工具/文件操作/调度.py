'''主调度：把一次请求分派到对应规则，并把规则装成文件系统方法集。请求与结果都是跨包 dict。
补丁在调用方进程里应用，应用与存回之间靠取文本时的版本令牌守住过期
'''
from dataclasses import dataclass
from ...文件系统.文件补丁 import 应用修改块
from ...文件系统.文件系统 import 补丁不匹配,文件过大,同一目标
from .异常 import 构造失败
from .读取 import (
    码元数,
    规范行尾,
    本次工作目录,
    解析操作,
    状态操作,
    链接状态操作,
    列举操作,
    读取操作,
    步进读取操作,
    读取字节操作,
)
from .变更 import 写入操作,编辑操作,取文本操作,存文本操作,删除操作,移动操作

操作表={
    'resolve':解析操作,
    'stat':状态操作,
    'list':列举操作,
    'lstat':链接状态操作,
    'read':读取操作,
    'text':步进读取操作,
    'bytes':读取字节操作,
    'write':写入操作,
    'edit':编辑操作,
    'load':取文本操作,
    'store':存文本操作,
    'delete':删除操作,
    'move':移动操作,
}

def 执行操作(请求,环境):
    '''执行一次文件操作。

    规则只读请求与机器描述，不持有模块状态：环境一侧把它放到文件所在的机器上跑，
    因此这里既不缓存也不跨请求记住任何东西
    '''
    规则=操作表[请求['op']]
    return 规则(请求,环境)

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
    def __init__(自身,运行器,选项):
        '记下运行器与转换。构造时不接触任何机器'
        自身.运行器=运行器
        自身.选项=选项

    def 运行(自身,请求,沙箱政策=None):
        '把一条请求交给运行器。沙箱政策随变更一起送出，读类操作不带'
        return 自身.运行器(请求,沙箱政策)

    def 展开(自身,路径):
        '调用方给的路径先经扩展，再进请求。没有扩展时原样'
        if 自身.选项.路径展开 is None:
            return 路径
        return 自身.选项.路径展开(路径)

    def 解析(自身,路径,选项=None):
        '解析路径成稳定目标。目标是本包交出的 dict，调用方只把它当不透明身份用'
        结果=自身.运行({'op':'resolve','path':自身.展开(路径),'cwd':本次工作目录(选项,自身.选项.工作目录)})
        return {'targetKey':自身.选项.目标键(结果['real']),'displayPath':结果['display']}

    def 进程路径(自身,目标):
        '目标在执行世界里的规范路径，可交给同一台机器上的其它能力'
        return 自身.选项.目标路径(目标)

    def 状态(自身,目标):
        '跟随链接的元数据；目标不存在时为空。跟随之后类型不会是 symlink'
        信息=自身.运行({'op':'stat','path':自身.进程路径(目标)})
        return None if 信息 is None else {'version':信息['version'],'type':信息['type'],'size':信息['size']}

    def 链接状态(自身,路径,选项=None):
        '不跟随末段链接的元数据；路径不存在时为空'
        信息=自身.运行({'op':'lstat','path':自身.展开(路径),'cwd':本次工作目录(选项,自身.选项.工作目录)})
        return None if 信息 is None else {'version':信息['version'],'type':信息['type'],'size':信息['size']}

    def 读取文本(自身,目标):
        '整个普通文本文件。二进制与非法 UTF-8 由规则拒绝'
        return 自身.运行({'op':'read','path':自身.进程路径(目标),'display':目标['displayPath']})

    def 流文本(自身,目标):
        '''以已解码文本块交出整个文件。

        环境连接按整条请求往返，分块没有收益，因此整段就是一块；调用方仍按迭代器消费
        '''
        yield 自身.读取文本(目标)

    def 读取字节(自身,目标,最大字节):
        '按上限读取原始字节。上限由调用方给，规则不猜默认值'
        return 自身.运行({'op':'bytes','path':自身.进程路径(目标),'display':目标['displayPath'],'maxBytes':最大字节})

    def 列目录(自身,目标):
        '按名称顺序列举直接子项。每项带已解析子目标与廉价元数据，从不读内容'
        条目表=自身.运行({'op':'list','path':自身.进程路径(目标),'display':目标['displayPath']})
        结果=[]
        for 条目 in 条目表:
            子项={'name':条目['name'],'type':'other' if 条目['info'] is None else 条目['info']['type'],
                'target':{'targetKey':自身.选项.目标键(条目['real']),'displayPath':条目['display']}}
            if 条目['info'] is not None:
                子项['version']=条目['info']['version']
                if 条目['info']['type']=='file':
                    子项['size']=条目['info']['size']
            结果.append(子项)
        return 结果

    def 写文本(自身,目标,内容,期望=None,沙箱政策=None):
        '''原子写入整文件文本。

        结果里的 after 是 LF 规范化后的新内容，与 before 同一基准，CRLF 覆盖才不会看起来每行都变了
        '''
        结果=自身.运行({
            'op':'write',
            'path':自身.进程路径(目标),
            'display':目标['displayPath'],
            'content':内容,
            'expected':期望,
            'basisMaxBytes':自身.选项.基准上限,
        },沙箱政策)
        return {'operation':结果['operation'],'version':结果['version'],'before':结果['before'],'after':规范行尾(内容)}

    def 写字节(自身,目标,数据,期望=None,沙箱政策=None):
        '原子写入整文件字节。字节没有 diff 基准，结果只报新版本'
        结果=自身.运行({
            'op':'write',
            'path':自身.进程路径(目标),
            'display':目标['displayPath'],
            'content':数据,
            'expected':期望,
            'basisMaxBytes':0,
        },沙箱政策)
        return {'operation':结果['operation'],'version':结果['version']}

    def 编辑文本(自身,目标,编辑,期望=None,沙箱政策=None):
        '原子字面量编辑。期望只带版本令牌，守卫在匹配之前生效'
        结果=自身.运行({
            'op':'edit',
            'path':自身.进程路径(目标),
            'display':目标['displayPath'],
            'edit':编辑,
            'expected':None if 期望 is None else 期望['version'],
        },沙箱政策)
        return {'version':结果['version'],'before':结果['before'],'after':结果['after']}

    def 补丁文本(自身,目标,修改块表,期望=None,沙箱政策=None):
        '''补丁在调用方进程里应用，再按取到的版本存回。

        取文本与存文本是两条请求；两次之间目标被改过时，存文本报版本过期
        '''
        读出=自身.运行({
            'op':'load',
            'path':自身.进程路径(目标),
            'display':目标['displayPath'],
            'verb':'patch',
            'expected':None if 期望 is None else 期望['version'],
        },沙箱政策)
        之后=自身.应用补丁(目标,读出['content'],修改块表)
        存储=自身.运行({
            'op':'store',
            'path':自身.进程路径(目标),
            'display':目标['displayPath'],
            'verb':'patch',
            'content':之后,
            'crlf':读出['crlf'],
            'version':读出['version'],
        },沙箱政策)
        return {'version':存储['version'],'before':读出['content'],'after':之后}

    def 应用补丁(自身,目标,内容,修改块表):
        '把有序修改块应用到 LF 正文。没有修改块就原样返回，失败报补丁不匹配而不是交出半截文本'
        if 修改块表 is None:
            return 内容
        结果=应用修改块(内容,修改块表)
        if not 结果['成功']:
            失败=结果['失败']
            raise 构造失败(补丁不匹配,f'不能补丁「{目标["displayPath"]}」：补丁第 {失败["修改块行号"]} 行的修改块（{失败["阶段"]}）不匹配')
        上限=自身.选项.文本码元上限
        if 上限 is not None and 码元数(内容)+码元数(结果['之后'])>上限:
            raise 构造失败(文件过大,f'不能补丁「{目标["displayPath"]}」：结果超过环境连接能承载的大小')
        return 结果['之后']

    def 删除文件(自身,目标,期望=None,沙箱政策=None):
        '删除普通文件，并交出被删内容的基准（拿不到时为空）'
        结果=自身.运行({
            'op':'delete',
            'path':自身.进程路径(目标),
            'display':目标['displayPath'],
            'expected':None if 期望 is None else 期望['version'],
            'basisMaxBytes':自身.选项.基准上限,
        },沙箱政策)
        return {'before':结果['before']}

    def 有限基准(自身,文本):
        '基准按字节上限取舍。达到上限就不给，因为它要和 before 一起装进一条结果'
        if len(文本.encode('utf-8'))<自身.选项.基准上限:
            return 文本
        return None

    def 移动文件(自身,源目标,目的地,移动选项,沙箱政策=None):
        '''把源（必要时先应用修改块）发布到目的地，再删掉源。

        源与目的地是同一目标时直接拒绝，因为删除自己的成果没有意义。
        源删除失败不撤销已发布的目的地，而是作为结果里的源失败字段交回
        '''
        if 源目标['targetKey']==目的地['targetKey']:
            raise 构造失败(同一目标,f'不能把「{源目标["displayPath"]}」移动到它自己')

        # 选项里没有的期望键当作没给
        期望源=移动选项['expectedSource'] if 'expectedSource' in 移动选项 else None
        期望目的地=移动选项['expectedDestination'] if 'expectedDestination' in 移动选项 else None
        读出=自身.运行({
            'op':'load',
            'path':自身.进程路径(源目标),
            'display':源目标['displayPath'],
            'verb':'move',
            'expected':None if 期望源 is None else 期望源['version'],
            'destination':{'path':自身.进程路径(目的地),'display':目的地['displayPath'],'expected':期望目的地},
        },沙箱政策)
        之后=自身.应用补丁(源目标,读出['content'],移动选项['hunks'] if 'hunks' in 移动选项 else None)
        移动=自身.运行({
            'op':'move',
            'source':自身.进程路径(源目标),
            'sourceDisplay':源目标['displayPath'],
            'sourceVersion':读出['version'],
            'destination':自身.进程路径(目的地),
            'destinationDisplay':目的地['displayPath'],
            'content':之后,
            'crlf':读出['crlf'],
            'expected':期望目的地,
            'basisMaxBytes':自身.选项.基准上限,
        },沙箱政策)

        # 源正文单独做有限基准，目的地前后文用移动结果
        结果={
            'sourceBefore':自身.有限基准(读出['content']),
            'destination':{'operation':移动['operation'],'version':移动['version'],'before':移动['before'],'after':之后},
        }
        if 移动['sourceFailure'] is None:
            结果['sourceDeleted']=True
        else:
            结果['sourceDeleted']=False
            结果['sourceFailure']=移动['sourceFailure']
        return 结果
