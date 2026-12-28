package com.aifamily.operator

import android.app.Activity
import android.os.Bundle
import android.content.Intent
import android.net.Uri
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(40, 48, 40, 24)
        }
        val title = TextView(this).apply {
            text = "AI FAMILY Operator\n\nРанний прототип подключения Android к серверу."
            textSize = 20f
        }
        val server = EditText(this).apply {
            hint = "HTTPS адрес backend, например https://example.hokas.net"
            setSingleLine(true)
        }
        val device = EditText(this).apply {
            hint = "ID устройства (например android-main)"
            setSingleLine(true)
        }
        val token = EditText(this).apply {
            hint = "DEVICE_TOKEN"
            setSingleLine(true)
        }
        val status = TextView(this).apply { text = "Сервис не подключён." }
        val save = Button(this).apply {
            text = "Сохранить параметры"
            setOnClickListener {
                getSharedPreferences("operator", MODE_PRIVATE).edit()
                    .putString("server", server.text.toString().trim().trimEnd('/'))
                    .putString("device", device.text.toString().trim())
                    .putString("token", token.text.toString().trim())
                    .apply()
                status.text = "Параметры сохранены локально. Фоновое выполнение пока не включено."
            }
        }
        val help = Button(this).apply {
            text = "Открыть документацию backend"
            setOnClickListener {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://github.com/chughuka-sudo/MyA/tree/main/backend")))
            }
        }
        layout.addView(title)
        layout.addView(server)
        layout.addView(device)
        layout.addView(token)
        layout.addView(save)
        layout.addView(status)
        layout.addView(help)
        setContentView(layout)
    }
}
