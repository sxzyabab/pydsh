'宿主配置与浏览器偏好草稿共用的校验'
lazy import re
lazy from ...工具.值 import 解析数据类,字段

__all__=['翻译偏好']


@解析数据类(错误=ValueError)
class 翻译偏好:
    '宿主已接受的翻译提供方与目标语言；目标语言 auto 表示跟随界面'
    提供方:str=字段(键名='provider')
    目标语言:str=字段(键名='targetLanguage')
    提供方选项=('bing','google','deepseek-account','deepseek-official')#显式提供方，不回落到别的
    语言模式=re.compile(r'^(?:auto|[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*)\Z')#auto 或语言代码

    def __post_init__(自身):
        '提供方与目标语言必须落在允许取值内'
        if not 翻译偏好.是合法提供方(自身.提供方):
            raise ValueError('翻译提供方必须是 bing、google、deepseek-account 或 deepseek-official')
        if not 翻译偏好.是合法语言(自身.目标语言):
            raise ValueError('目标语言必须是 auto 或语言代码')

    @staticmethod
    def 是合法提供方(文本):
        '宿主配置和浏览器草稿共同接受的提供方取值'
        return isinstance(文本,str) and 文本 in 翻译偏好.提供方选项

    @staticmethod
    def 是合法语言(文本):
        'auto 或 BCP 47 风格的语言代码'
        return isinstance(文本,str) and 翻译偏好.语言模式.fullmatch(文本) is not None

    def 实际目标语言(自身,界面语言):
        'auto 落到界面语言，其余用显式目标语言'
        if 自身.目标语言=='auto':
            return 界面语言
        return 自身.目标语言

    def 接受目标语言(自身,目标语言):
        'auto 接受请求里的任意显式语言；否则必须等于已接受目标语言'
        return 自身.目标语言=='auto' or 目标语言==自身.目标语言

    def 匹配请求(自身,请求):
        '浏览器侧请求必须与已接受的提供方和目标语言一致'
        return 请求.提供方==自身.提供方 and 自身.接受目标语言(请求.目标语言)
