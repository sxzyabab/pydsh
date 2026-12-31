'''对话框里的共用部件：字段、下拉、选项卡、失败块、就绪块与整张对话框壳
这里只拼描述，不读快照也不改状态，回调一律由调用方造好
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import (
    a,
    button,
    div,
    h3,
    label,
    li,
    option,
    p,
    select,
    span,
    ul,
)
lazy from ...客户端.ui_基础界面组件 import 按钮
lazy from ...客户端.ui_基础界面组件 import 模态规格,模态样式模块
lazy from ...客户端.ui_基础界面组件 import 状态点标记
lazy from ...客户端.ui_基础界面组件 import 受控输入,受控输入规格
lazy from .文案 import 文案工具
lazy from .数据 import 已就绪,无法检查,未就绪
lazy from .控制器 import 检查中,检查失败,检查完成
lazy from .样式_对话框 import 样式模块
lazy from .异常 import 即时通讯绑定界面错误
if 仅类型检查:
    from .文案 import 失败简报
    from .控制器 import 检查记录

__all__=['部件工具']


class 部件工具:
    '对话框共用部件的描述构造'

    @staticmethod
    def 字段(标识:str,标题:str,文本:str,变更:可调用,占位:str|None=None,问题:str|None=None,密钥:bool=False,禁用:bool=False)->object:
        '一个带标签的输入框。问题写在框下，同时把框标成无效'
        框规格=受控输入规格(
            文本=文本,
            类名='输入',
            标识=标识,
            占位=占位,
            类型='password' if 密钥 else 'text',
            禁用=禁用,
            自动完成='new-password' if 密钥 else None,
            无效=问题 is not None,
            描述于=None if 问题 is None else 标识+'-问题',
            附加属性={'data-dsh-css':样式模块},
        )
        子=[
            label({'class':'字段标签','data-dsh-css':样式模块,'htmlFor':标识},标题),
            受控输入(框规格,受控输入.交给变更文本(变更)),
        ]
        if 问题 is not None:
            子.append(p({'id':标识+'-问题','class':'问题','data-dsh-css':样式模块},问题))
        return div({'class':'字段','data-dsh-css':样式模块},*子)

    @staticmethod
    def 选择字段(标识:str,标题:str,当前值:str,条目列:tuple,变更:可调用,占位文案:str='请选择…')->object:
        '一个原生下拉。条目列是 值 与 文字 的二元组；当前值不在其中就落到占位项'
        项=[]
        命中=False
        for 值,文字 in 条目列:
            if 值==当前值:
                命中=True
            属性={'value':值}
            if 值==当前值:
                属性['selected']=True
            项.append(option(属性,文字))
        if not 命中:
            项.insert(0,option({'value':'','selected':True},占位文案))

        def 选了(事件:object):
            '把选中的值交给调用方'
            变更(事件.target.value)
        return div({'class':'字段','data-dsh-css':样式模块},
            label({'class':'字段标签','data-dsh-css':样式模块,'htmlFor':标识},标题),
            select({
                'id':标识,
                'class':'选择',
                'data-dsh-css':样式模块,
                '已变更时':选了,
            },*项))

    @staticmethod
    def 选项卡(选中:bool,标题:str,说明:str|None,按下:可调用,画稿:object=None)->object:
        '一张互斥选择卡。选中态写在 aria-checked 上，由样式表描边'
        子=[]
        if 画稿 is not None:
            子.append(span({'class':'选项卡画稿','data-dsh-css':样式模块},画稿))
        文字子=[span({'class':'选项卡题','data-dsh-css':样式模块},标题)]
        if 说明 is not None:
            文字子.append(span({'class':'选项卡述','data-dsh-css':样式模块},说明))
        子.append(span({'class':'选项卡文','data-dsh-css':样式模块},*文字子))
        return button({
            'type':'button',
            'role':'radio',
            'class':'选项卡',
            'data-dsh-css':样式模块,
            'aria-checked':'true' if 选中 else 'false',
            '被点击时':按下,
        },*子)

    @staticmethod
    def 选项卡组(标签:str,卡列:list)->object:
        '一组互斥选择卡'
        return div({'class':'卡片组','data-dsh-css':样式模块,'role':'radiogroup','aria-label':标签},*卡列)

    @staticmethod
    def 分段标题(文字:str)->object:
        '对话框正文里一段的小标题'
        return h3({'class':'段标题','data-dsh-css':样式模块},文字)

    @staticmethod
    def 失败块(失败:失败简报)->object:
        '一次动作失败：摘要一行，认不出的失败再带原文'
        子=[span({},失败.摘要)]
        if 失败.细节 is not None:
            子.append(span({'class':'失败细','data-dsh-css':样式模块},失败.细节))
        return p({'class':'失败','data-dsh-css':样式模块,'role':'alert'},*子)

    @staticmethod
    def 就绪块(记录:检查记录|None)->object:
        '一次就绪检查：检查中、检查失败、已就绪、读不出，或者问题清单'
        if 记录 is None:
            return p({'class':'就绪行','data-dsh-css':样式模块,'role':'status'},
                状态点标记(状态='ongoing',边长=14),'尚未检查')
        if isinstance(记录,检查中):
            return p({'class':'就绪行','data-dsh-css':样式模块,'role':'status'},
                状态点标记(状态='ongoing',边长=14),'正在检查配置…')
        if isinstance(记录,检查失败):
            return p({'class':'就绪行','data-dsh-css':样式模块,'role':'status'},
                状态点标记(状态='warning',边长=14),'无法检查配置：'+记录.简报.摘要)
        if isinstance(记录,检查完成):
            就绪=记录.就绪
            if isinstance(就绪,已就绪):
                return p({'class':'就绪行','data-dsh-css':样式模块,'role':'status'},
                    状态点标记(状态='done'),'应用已配置完成，可以使用')
            if isinstance(就绪,无法检查):
                return p({'class':'就绪行','data-dsh-css':样式模块,'role':'status'},
                    状态点标记(状态='warning'),'无法检查配置：'+就绪.原因)
            if isinstance(就绪,未就绪):
                等待=就绪.是全部等待审批()
                项列=[]
                for 问题 in 就绪.问题列:
                    子=[span({},文案工具.问题文(问题))]
                    if 问题.项列 is not None and len(问题.项列)>0:
                        子.append(span({'class':'问题细','data-dsh-css':样式模块},'、'.join(问题.项列)))
                    if 问题.地址 is not None:
                        子.append(a({
                            'class':'问题链接',
                            'data-dsh-css':样式模块,
                            'href':问题.地址,
                            'target':'_blank',
                            'rel':'noreferrer',
                        },'前往平台查看' if 问题.是等待审批() else '前往平台处理'))
                    项列.append(li({'class':'问题项','data-dsh-css':样式模块},*子))
                return div({'class':'就绪','data-dsh-css':样式模块},
                    p({'class':'就绪行','data-dsh-css':样式模块,'role':'status'},
                        状态点标记(状态='ongoing' if 等待 else 'warning'),
                        '应用正在等待审批' if 等待 else '应用还需要'),
                    ul({'class':'问题列','data-dsh-css':样式模块,'aria-label':'应用还需要'},*项列))
            raise 即时通讯绑定界面错误('无法识别的就绪报告：'+type(就绪).__name__)
        raise 即时通讯绑定界面错误('无法识别的检查记录：'+type(记录).__name__)

    @staticmethod
    def 行按钮(文字:str,按下:可调用,禁用:bool=False)->object:
        '页脚上的次要动作'
        return 按钮(子节点=文字,变体='outline',禁用=禁用,按下=按下)

    @staticmethod
    def 主按钮(文字:str,按下:可调用,禁用:bool=False,危险:bool=False)->object:
        '页脚上的主动作。危险时用描边红字'
        return 按钮(子节点=文字,变体='outline' if 危险 else 'primary',
            禁用=禁用,按下=按下,附加类='危险' if 危险 else None)

    @staticmethod
    def 对话框框(标题:str,说明:str|None,关闭:可调用,正文:list,页脚列:list)->object:
        '整张对话框：遮罩、标题、关闭钮、正文与页脚。关闭走调用方给的回调'
        规格=模态规格.从份额({
            'open':True,
            'title':标题,
            'description':说明,
            'closeLabel':'关闭',
            'onClose':关闭,
            'children':正文,
            'footer':页脚列,
            'class':'框',
        })
        return div({'class':'root','data-dsh-css':模态样式模块},*规格.拼对话框(关闭))
