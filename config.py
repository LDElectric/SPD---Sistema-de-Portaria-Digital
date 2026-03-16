from PyQt5 import QtCore

class SettingsManager(QtCore.QSettings):
    def __init__(self, filename, parent=None):
        super().__init__(filename, QtCore.QSettings.IniFormat, parent)