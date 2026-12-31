'存储、程序输入和编辑器恢复共用的语义草稿'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy import re

__all__=['草稿','草稿工具']

命令令牌样式=re.compile(r'^/\S')


@数据类(frozen=True)
class 草稿:
    '''一份编辑器草稿：原文、引用与已认领的命令令牌。
    引用来自输入触发包的编解码，形态由那一边的线协议定，这里原样带着；
    集合用 tuple，所以草稿按值相等，也可以当缓存键。'''
    文本:str=''
    引用:tuple=()
    命令令牌:object=None

    def 转字典(自身)->dict:
        '交给编辑器动作与存储的完整字典树'
        出={'text':自身.文本,'references':[草稿工具.复制引用(项) for 项 in 自身.引用]}
        if 自身.命令令牌 is not None:
            出['command']={'token':自身.命令令牌}
        return 出

    def 是空白(自身)->bool:
        '没有文字也没有引用'
        return 自身.文本=='' and len(自身.引用)==0


class 草稿工具:
    '草稿与引用的纯操作：引用复制、合法性校验与三种入口的解析'

    @staticmethod
    def 复制引用(引用:dict)->dict:
        '去掉编辑器本地出现标识，只留语义字段'
        出={
            'source':引用['source'],
            'ref':引用['ref'],
            'offset':引用['offset'],
            'length':引用['length'],
            'label':引用['label'],
            'clipboardText':引用['clipboardText'],
        }
        if 引用.get('appearance') is not None:
            出['appearance']=引用['appearance']
        if 引用.get('invalid') is not None:
            出['invalid']=引用['invalid']
        return 出

    @staticmethod
    def 合法(值:object)->bool:
        '命令在文首，引用按顺序、不重叠，并等于剪贴板原文'
        if not isinstance(值,dict) or not isinstance(值.get('text'),str) or not isinstance(值.get('references'),list):
            return False
        命令=值.get('command')
        拼写=None
        if isinstance(命令,dict) and isinstance(命令.get('token'),str):
            拼写=命令['token'].rstrip()
            if 命令令牌样式.match(拼写) is None or not 值['text'].startswith(拼写):
                return False
        止=0 if 拼写 is None else len(拼写)
        for 引用 in 值['references']:
            if not isinstance(引用,dict):
                return False
            if not isinstance(引用.get('offset'),int) or 引用['offset']<0:
                return False
            if not isinstance(引用.get('length'),int) or 引用['length']<=0:
                return False
            if 引用['offset']<止 or 引用['length']!=len(引用.get('clipboardText') or ''):
                return False
            止=引用['offset']+引用['length']
            if 止>len(值['text']) or 值['text'][引用['offset']:止]!=引用['clipboardText']:
                return False
        return True

    @staticmethod
    def 从原始(输入:object)->草稿:
        '把纯文本或调用方结构收成编辑器可导入的草稿'
        if isinstance(输入,str):
            return 草稿(文本=输入)
        if isinstance(输入,草稿):
            return 输入
        引用=tuple(草稿工具.复制引用(项) for 项 in 输入['references'])
        令牌=None
        if 输入.get('command') is not None:
            令牌=输入['command']['token']
        return 草稿(文本=输入['text'],引用=引用,命令令牌=令牌)

    @staticmethod
    def 解析存储(值:object)->草稿|None:
        '接受旧的纯字符串与已包装的草稿。结构不合法则没有结果'
        if isinstance(值,str):
            return 草稿(文本=值)
        if isinstance(值,草稿):
            return 值
        if not 草稿工具.合法(值):
            return None
        引用=tuple(草稿工具.复制引用(项) for 项 in 值['references'])
        令牌=None
        if isinstance(值.get('command'),dict) and isinstance(值['command'].get('token'),str):
            令牌=值['command']['token']
        return 草稿(文本=值['text'],引用=引用,命令令牌=令牌)

    @staticmethod
    def 快照(文本:str,出现列:object,命令令牌:object=None)->草稿:
        '导出引用身份，不带编辑器本地出现标识'
        return 草稿(
            文本=文本,
            引用=tuple(草稿工具.复制引用(项) for 项 in 出现列),
            命令令牌=命令令牌,
        )
