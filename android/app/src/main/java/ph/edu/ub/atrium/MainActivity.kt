package ph.edu.ub.atrium

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import ph.edu.ub.atrium.ui.AtriumApp
import ph.edu.ub.atrium.ui.AtriumTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            AtriumTheme {
                AtriumApp(TokenStore(this))
            }
        }
    }
}
