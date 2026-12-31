'文件系统沙箱的路径包含判定'
from __future__ import annotations
lazy import os,sys

class 包含判定工具:
    '路径是否位于某个根之下：先比词法前缀，再沿已存在祖先比设备号与 inode'

    @staticmethod
    def 是否缺失(错误:Exception)->bool:
        'ENOENT 与 ENOTDIR。NotADirectoryError 是 FileNotFoundError 的子类'
        return isinstance(错误,FileNotFoundError)

    @staticmethod
    def 可比较路径(路径:str,区分大小写:bool)->str:
        '区分大小写时原样返回，否则折成小写'
        if 区分大小写:
            return 路径
        return 路径.lower()

    @staticmethod
    def 是否词法位于下(路径:str,根:str,区分大小写:bool)->bool:
        '只比拼写：根与路径相同，或路径以根加分隔符开头'
        可比较目标=包含判定工具.可比较路径(路径,区分大小写)
        可比较根=包含判定工具.可比较路径(根,区分大小写)
        if 可比较目标==可比较根:
            return True
        分隔=os.sep
        前缀=可比较根 if 可比较根.endswith(分隔) else 可比较根+分隔
        return 可比较目标.startswith(前缀)

    @staticmethod
    def 若存在则状态(路径:str)->object|None:
        '路径存在则返回 os.stat 结果，缺失则 None'
        try:
            return os.stat(路径)
        except OSError as 错误:
            if 包含判定工具.是否缺失(错误):
                return None
            raise 错误

    @staticmethod
    def 同一身份(左:object,右:object)->bool:
        '设备号与 inode 都相同才算同一身份'
        return 左.st_dev==右.st_dev and 左.st_ino==右.st_ino

    @staticmethod
    def 是否路径位于下(路径:str,根:str,区分大小写:bool|None=None)->bool:
        '拼写不同时沿已存在祖先比对身份，以识别 Windows 长名和 8.3 别名。'
        if 区分大小写 is None:
            区分大小写=sys.platform!='win32'#非win32区分大小写
        if 包含判定工具.是否词法位于下(路径,根,区分大小写):
            return True
        根信息=包含判定工具.若存在则状态(根)
        if 根信息 is None:
            return False
        祖先=路径
        while True:
            祖先信息=包含判定工具.若存在则状态(祖先)
            if 祖先信息 is not None and 包含判定工具.同一身份(祖先信息,根信息):
                return True
            父路径=os.path.dirname(祖先)
            if 父路径==祖先:#已到文件系统根
                return False
            祖先=父路径
