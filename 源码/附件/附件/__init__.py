'抽象附件存储服务。须加载具体后端'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import 标识构造,异常,准入,请求投影,类型
lazy from .标识构造 import 附件标识工具
lazy from .异常 import 附件错误,图像准入错误,附件不存在
lazy from .准入 import 准入工具
lazy from . import 准入
lazy from .请求投影 import 请求投影工具
lazy from .类型 import (
    图像媒体类型,投影尺寸,图像附件限额,规范化策略,
    保存图像附件,保存文件附件,保存文件流附件,图像附件引用,文件附件引用,已存储图像,
    图像请求目标,请求图像附件,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=[
    '附件标识工具','附件错误','图像准入错误','附件不存在',
    '准入工具','请求投影工具',
    '图像媒体类型','投影尺寸','图像附件限额','规范化策略','保存图像附件','保存文件附件',
    '保存文件流附件','图像附件引用','文件附件引用','已存储图像','图像请求目标','请求图像附件',
    '附件插件',
]

class 附件插件(服务):
    '不可变二进制附件。实现方在发出引用之前核对字节'
    def __init__(自身,上下文:上下文):
        '以 attachments 名安装。抽象包被直接当插件加载时保持原来的响亮失败'
        if type(自身) is 附件插件:
            raise 附件错误('@deepseek-ai/dsh-attachment 是抽象附件服务，请改加载后端实现')
        super().__init__(上下文,'attachments')

    @property
    def 图像限额(自身)->图像附件限额:
        '这一部署的图像上限'
        raise NotImplementedError('未实现 AttachmentStore.imageLimits')

    def 校验图像(自身,输入:保存图像附件):
        '验证一张图，不落盘。批次要先验证完每一张再保存'
        raise NotImplementedError('未实现 AttachmentStore.validateImage')

    def _校验图像批次(自身,输入列表:list):
        '张数、总字节和媒体类型。通过之前不写任何一张'
        限额=自身.图像限额
        if len(输入列表)>限额.每消息最大张数:
            raise 图像准入错误(
                f'一条消息最多 {限额.每消息最大张数} 张图像，这次给了 {len(输入列表)} 张'
            )
        总字节=sum(len(项.数据) for 项 in 输入列表)
        if 总字节>限额.每消息最大字节:
            raise 图像准入错误(
                f'一条消息的图像合计不能超过 {限额.每消息最大字节} 字节，这次是 {总字节} 字节'
            )
        for 输入 in 输入列表:
            if 输入.媒体类型 not in 限额.媒体类型:
                raise 图像准入错误(
                    f'此部署不接受图像类型 {输入.媒体类型}，受支持的是 {"、".join(限额.媒体类型)}'
                )

    def 保存图像批次(自身,输入列表:list)->tuple:
        '先验证全部，再按原顺序提交'
        自身._校验图像批次(输入列表)
        for 输入 in 输入列表:
            自身.校验图像(输入)
        引用列表=[]
        for 输入 in 输入列表:
            引用列表.append(自身.保存图像(输入))
        return tuple(引用列表)

    def 准入提示内容(自身,内容:list)->list:
        '把还带着 base64 的图像换成耐久引用。已经存过的图像只计入张数和字节'
        #提示块是线协议形状，入口按键读
        编码图像=[]
        存下的图像=[]
        for 块 in 内容:
            if 块['type']!='image':
                continue
            if 'attachment' in 块:
                存下的图像.append(块)
            else:
                编码图像.append(块)

        if len(存下的图像)>0:
            编码字节=0
            for 块 in 编码图像:
                文本=块['data']
                填充=2 if 文本.endswith('==') else (1 if 文本.endswith('=') else 0)
                编码字节+=(len(文本)*3)//4-填充
            存下字节=0
            for 块 in 存下的图像:
                存下字节+=块['encodedBytes']
            限额=自身.图像限额
            张数=len(编码图像)+len(存下的图像)
            if 张数>限额.每消息最大张数:
                raise 图像准入错误(
                    f'一条消息最多 {限额.每消息最大张数} 张图像，这次给了 {张数} 张'
                )
            if 编码字节+存下字节>限额.每消息最大字节:
                raise 图像准入错误(
                    f'一条消息的图像合计不能超过 {限额.每消息最大字节} 字节，这次是 {编码字节+存下字节} 字节'
                )

        引用列表=() if len(编码图像)==0 else 准入工具.准入编码图像批次(自身,编码图像)
        游标=0
        结果=[]
        for 块 in 内容:
            if 块['type']=='text':
                结果.append({'type':'text','text':块['text']})
            elif 块['type']=='file':
                结果.append({'type':'file','attachment':块['attachment']})
            elif 'attachment' in 块:
                结果.append({'type':'image','attachment':块['attachment']})
            else:
                结果.append({'type':'image','attachment':引用列表[游标]})
                游标+=1
        return 结果

    def 准入编码文件(自身,文件:dict)->文件附件引用:
        '把一条 base64 文件解出来，按原字节提交'
        return 准入.准入工具.准入编码文件(自身,文件)

    def 保存图像(自身,输入:保存图像附件)->图像附件引用:
        '验证并提交一张图，返回规范化引用'
        raise NotImplementedError('未实现 AttachmentStore.saveImage')

    def 读取图像(自身,引用:图像附件引用)->已存储图像:
        '读回一张图，并核对字节仍和引用一致'
        raise NotImplementedError('未实现 AttachmentStore.readImage')

    def 图像宿主路径(自身,引用:图像附件引用):
        '宿主文件后端返回绝对路径。其他后端没有路径'
        return None

    def 保存文件(自身,输入:保存文件附件)->文件附件引用:
        '按原字节提交一份文件。没有这个能力的后端拒绝'
        raise 附件错误('已挂载的附件提供方不支持存储逐字文件')

    def 保存文件流(自身,输入:保存文件流附件)->文件附件引用:
        '从有界块按原字节提交一份文件。没有这个能力的后端拒绝'
        raise 附件错误('已挂载的附件提供方不支持流式传输逐字文件')

    def 读取文件流(自身,引用:文件附件引用):
        '按有界块读回原字节文件。没有这个能力的后端拒绝'
        raise 附件错误('已挂载的附件提供方不支持读取逐字文件')

    def 文件宿主路径(自身,引用:文件附件引用):
        '宿主文件后端返回原字节文件的绝对路径'
        return None

    def 读取图像请求(自身,引用:图像附件引用,目标:图像请求目标)->请求图像附件:
        '从已存储的规范化图像做出请求版本。没有这个能力的后端拒绝'
        raise 附件错误('已挂载的附件提供方不支持派生模型请求图像')

default=附件插件
