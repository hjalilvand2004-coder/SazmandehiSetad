package ir.sazmandehi.setad.data

import android.content.Context
import android.content.SharedPreferences
import com.google.gson.Gson

/** وضعیت نشست کاربر + آدرس سرور (پیش‌فرض: سرور مرکزی) */
object Session {
    const val DEFAULT_SERVER = "http://188.212.96.235:8069"
    private const val PREFS_NAME = "sazmandehi_session"

    private lateinit var prefs: SharedPreferences
    private val gson = Gson()

    val demoAccounts: List<Triple<String, String, String>> = listOf(
        Triple("company", "شرکت زیرمجموعه", "🏢"),
        Triple("group", "هلدینگ (گروه)", "🏦"),
        Triple("hqhr", "منابع انسانی ستاد", "🏛️"),
        Triple("tcg", "کارمندیابی TCG", "🧪"),
        Triple("security", "حراست", "🛡️"),
        Triple("selection", "گزینش", "🔍"),
        Triple("admin", "مدیر سامانه", "⚙️"),
    )

    fun init(context: Context) {
        prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
    }

    var serverUrl: String
        get() = prefs.getString("server_url", DEFAULT_SERVER)?.takeIf { it.isNotBlank() } ?: DEFAULT_SERVER
        set(v) {
            prefs.edit().putString("server_url", v.trimEnd('/')).apply()
        }

    var token: String?
        get() = prefs.getString("token", null)
        set(v) {
            prefs.edit().putString("token", v).apply()
        }

    var user: UserDto?
        get() = prefs.getString("user", null)?.let { gson.fromJson(it, UserDto::class.java) }
        set(v) {
            prefs.edit().putString("user", v?.let { gson.toJson(it) }).apply()
        }

    val isLoggedIn: Boolean
        get() = !token.isNullOrBlank()

    fun logout() {
        token = null
        user = null
    }
}
