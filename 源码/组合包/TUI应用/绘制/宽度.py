'''显示宽度。宽度按终端列算，不按码位数算；ZWJ 序列整体算一个字形'''
from __future__ import annotations
import unicodedata as 单码库
from ..异常 import 样式错误

__all__=['宽度工具']

零宽类别=('Mn','Me','Cf')
宽类=('W','F')
连接符='\u200d'

class 宽度工具:
    '按终端列量文本：单码宽度、簇切分、折行、截断与清洗'
    @staticmethod
    def 字符宽度(字符:str)->int:
        '一个码位单独占多少列，不含与相邻字符的合并'
        if 字符=='\t':
            return 4
        码=ord(字符)
        if 0x20<=码<0x7f:#ASCII单列，免查表
            return 1
        if 单码库.combining(字符)!=0:
            return 0
        if 单码库.category(字符) in 零宽类别:
            return 0
        return 2 if 单码库.east_asian_width(字符) in 宽类 else 1

    @staticmethod
    def 簇列表(文本:str)->list:
        '按显示簇切分，交回 [(片段,列宽)]。文本不得含换行；ZWJ 整簇按两列算。'
        if '\n' in 文本:
            raise 样式错误('簇列表不接受换行，调用方先按行拆')
        if 文本.isascii() and 文本.isprintable():#纯 ASCII 没有组合与双宽，逐字符即簇
            return [(字符,1) for 字符 in 文本]
        结果=[]
        for 字符 in 文本:
            宽=宽度工具.字符宽度(字符)
            if len(结果)>0 and (宽==0 or 结果[-1][0].endswith(连接符)):
                前段,前列=结果[-1]
                结果[-1]=(前段+字符,前列 if 宽==0 else max(前列,宽))
                continue
            结果.append((字符,宽))
        return 结果

    @staticmethod
    def 字符串宽度(文本:str)->int:
        '整行文本的显示列数'
        文本=宽度工具.洗净(文本)#与画布写出同一套清洗，控制符不占列
        if 文本.isascii() and 文本.isprintable():#与簇列表同一档快路径
            return len(文本)
        总=0
        for _,宽 in 宽度工具.簇列表(文本):
            总+=宽
        return 总

    @staticmethod
    def 洗净(文本:object)->str:
        '把控制字符洗掉再交给终端。制表符换成四格，ESC 原样写出整屏会乱。'
        结果=[]
        for 字符 in str(文本):
            码=ord(字符)
            if 字符=='\t':
                结果.append('    ')
                continue
            if 码<0x20 or 0x7f<=码<0xa0:
                continue
            结果.append(字符)
        return ''.join(结果)

    @staticmethod
    def 切到宽度(文本:str,宽度:int)->tuple:
        '截到不超过宽度的最长前缀，不切开簇。交回 (前缀,实际宽度)'
        if 宽度<0:
            raise 样式错误('宽度不能为负')
        文本=宽度工具.洗净(文本)
        片段=[]
        已用=0
        for 段,宽 in 宽度工具.簇列表(文本):
            if 已用+宽>宽度:
                break
            片段.append(段)
            已用+=宽
        return ''.join(片段),已用

    @staticmethod
    def 折到宽度(文本:object,宽度:int)->list:
        '按显示宽度折成多行，超宽的单簇独占一行。含换行时先按逻辑行拆开'
        if 宽度<1:
            raise 样式错误('折行宽度必须大于零')
        if 文本=='':
            return ['']
        行表=[]
        for 逻辑行 in str(文本).split('\n'):
            清洗=宽度工具.洗净(逻辑行)
            if 清洗=='':
                行表.append('')
                continue
            当前=[]
            当前宽=0
            for 段,宽 in 宽度工具.簇列表(清洗):
                if 宽>宽度:
                    if 当前宽>0:
                        行表.append(''.join(当前))
                        当前=[]
                        当前宽=0
                    行表.append(段)
                    continue
                if 当前宽+宽>宽度 and 当前宽>0:
                    行表.append(''.join(当前))
                    当前=[]
                    当前宽=0
                当前.append(段)
                当前宽+=宽
            if len(当前)>0:
                行表.append(''.join(当前))
        if len(行表)==0:
            行表.append('')
        return 行表

    @staticmethod
    def 截中间(文本:str,宽度:int)->str:
        '过长时保留头尾，中间用省略号，全部按显示列算'
        if 宽度<=1:
            return 宽度工具.切到宽度(文本,宽度)[0]
        文本=宽度工具.洗净(文本)
        if 宽度工具.字符串宽度(文本)<=宽度:
            return 文本
        头,头宽=宽度工具.切到宽度(文本,宽度//2)
        反=[]
        尾部=文本[len(头):]
        可用=宽度-头宽-1
        while 尾部!='' and 可用>0:
            段,段宽=尾部[-1],宽度工具.字符宽度(尾部[-1])
            if 段宽>可用:
                break
            反.insert(0,段)
            可用-=段宽
            尾部=尾部[:-1]
        return 头+'…'+''.join(反)
