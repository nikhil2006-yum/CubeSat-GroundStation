# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'main_window.ui'
##
## Created by: Qt User Interface Compiler version 6.11.1
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QLabel, QMainWindow, QPushButton,
    QSizePolicy, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(2062, 900)
        MainWindow.setMinimumSize(QSize(1600, 900))
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.titlelabel = QLabel(self.centralwidget)
        self.titlelabel.setObjectName(u"titlelabel")
        self.titlelabel.setGeometry(QRect(440, 10, 272, 41))
        font = QFont()
        font.setPointSize(18)
        font.setBold(True)
        self.titlelabel.setFont(font)
        self.pressurelabel = QLabel(self.centralwidget)
        self.pressurelabel.setObjectName(u"pressurelabel")
        self.pressurelabel.setGeometry(QRect(380, 180, 111, 16))
        font1 = QFont()
        font1.setPointSize(14)
        self.pressurelabel.setFont(font1)
        self.humidityValue = QLabel(self.centralwidget)
        self.humidityValue.setObjectName(u"humidityValue")
        self.humidityValue.setGeometry(QRect(700, 120, 111, 41))
        self.humidityValue.setFont(font1)
        self.temperaturelabel = QLabel(self.centralwidget)
        self.temperaturelabel.setObjectName(u"temperaturelabel")
        self.temperaturelabel.setGeometry(QRect(360, 80, 151, 21))
        self.temperaturelabel.setFont(font1)
        self.humiditylabel = QLabel(self.centralwidget)
        self.humiditylabel.setObjectName(u"humiditylabel")
        self.humiditylabel.setGeometry(QRect(380, 130, 101, 21))
        self.humiditylabel.setFont(font1)
        self.temperatureValue = QLabel(self.centralwidget)
        self.temperatureValue.setObjectName(u"temperatureValue")
        self.temperatureValue.setGeometry(QRect(700, 70, 201, 41))
        self.temperatureValue.setFont(font1)
        self.pressureValue = QLabel(self.centralwidget)
        self.pressureValue.setObjectName(u"pressureValue")
        self.pressureValue.setGeometry(QRect(700, 170, 111, 31))
        self.pressureValue.setFont(font1)
        self.voltagelabel = QLabel(self.centralwidget)
        self.voltagelabel.setObjectName(u"voltagelabel")
        self.voltagelabel.setGeometry(QRect(350, 210, 141, 41))
        self.voltagelabel.setFont(font1)
        self.voltageValue = QLabel(self.centralwidget)
        self.voltageValue.setObjectName(u"voltageValue")
        self.voltageValue.setGeometry(QRect(700, 210, 161, 31))
        self.voltageValue.setFont(font1)
        self.currentlabel = QLabel(self.centralwidget)
        self.currentlabel.setObjectName(u"currentlabel")
        self.currentlabel.setGeometry(QRect(350, 260, 131, 31))
        self.currentlabel.setFont(font1)
        self.statuslabel = QLabel(self.centralwidget)
        self.statuslabel.setObjectName(u"statuslabel")
        self.statuslabel.setGeometry(QRect(380, 310, 121, 16))
        self.statuslabel.setFont(font1)
        self.currentValue = QLabel(self.centralwidget)
        self.currentValue.setObjectName(u"currentValue")
        self.currentValue.setGeometry(QRect(700, 260, 151, 31))
        self.currentValue.setFont(font1)
        self.statusValue = QLabel(self.centralwidget)
        self.statusValue.setObjectName(u"statusValue")
        self.statusValue.setGeometry(QRect(700, 300, 141, 31))
        self.statusValue.setFont(font1)
        self.startButton = QPushButton(self.centralwidget)
        self.startButton.setObjectName(u"startButton")
        self.startButton.setGeometry(QRect(360, 370, 161, 31))
        self.stopButton = QPushButton(self.centralwidget)
        self.stopButton.setObjectName(u"stopButton")
        self.stopButton.setGeometry(QRect(360, 440, 161, 31))
        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"MainWindow", None))
        self.titlelabel.setText(QCoreApplication.translate("MainWindow", u"CubeSat Ground Station", None))
        self.pressurelabel.setText(QCoreApplication.translate("MainWindow", u"Pressure:", None))
        self.humidityValue.setText(QCoreApplication.translate("MainWindow", u"0 %", None))
        self.temperaturelabel.setText(QCoreApplication.translate("MainWindow", u"Temperature:", None))
        self.humiditylabel.setText(QCoreApplication.translate("MainWindow", u"Humidity:", None))
        self.temperatureValue.setText(QCoreApplication.translate("MainWindow", u"0.0 \u00b0C", None))
        self.pressureValue.setText(QCoreApplication.translate("MainWindow", u"0hPa", None))
        self.voltagelabel.setText(QCoreApplication.translate("MainWindow", u"Battery Voltage:", None))
        self.voltageValue.setText(QCoreApplication.translate("MainWindow", u"0.0V", None))
        self.currentlabel.setText(QCoreApplication.translate("MainWindow", u"Battery Current:", None))
        self.statuslabel.setText(QCoreApplication.translate("MainWindow", u"Status:", None))
        self.currentValue.setText(QCoreApplication.translate("MainWindow", u"0.0A", None))
        self.statusValue.setText(QCoreApplication.translate("MainWindow", u"Idle", None))
        self.startButton.setText(QCoreApplication.translate("MainWindow", u"Start Simulation", None))
        self.stopButton.setText(QCoreApplication.translate("MainWindow", u"Stop Simulation", None))
    # retranslateUi

