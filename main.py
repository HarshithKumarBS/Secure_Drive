import os
import sys
import subprocess
from kivymd.app import MDApp
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDRaisedButton, MDFlatButton
from kivymd.uix.textfield import MDTextField
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, OneLineListItem
from kivymd.uix.filemanager import MDFileManager
from kivymd.uix.toolbar import MDTopAppBar
from key_encryption import encrypt_key, decrypt_key
from kivymd.uix.snackbar import MDSnackbar
from kivymd.uix.label import MDLabel

def show_snackbar(message, type="info"):
    """Safe Snackbar for all KivyMD versions (colored + modern)."""
    # Color themes for message type
    bg_color = {
        "info": (0.2, 0.2, 0.2, 1),
        "success": (0.1, 0.7, 0.1, 1),
        "error": (0.9, 0.2, 0.2, 1),
    }.get(type, (0.2, 0.2, 0.2, 1))

    # Create snackbar and manually add a text label
    snackbar = MDSnackbar(
        MDLabel(
            text=message,
            halign="center",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1)
        ),
        y=24,
        md_bg_color=bg_color,
        duration=2,
    )
    snackbar.open()

from database import Database
from auth import Auth
from encryption import OneTimePad

class LoginScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = Database()

        layout = MDBoxLayout(orientation="vertical", padding=50, spacing=20)
        self.title_label = MDLabel(
            text="SecureVault",
            halign="center",
            font_style="H3",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
        )
        self.username = MDTextField(hint_text="Username", icon_right="account")
        self.password = MDTextField(hint_text="Password", password=True, icon_right="eye-off")
        self.error_label = MDLabel(text="", theme_text_color="Error")

        login_button = MDRaisedButton(text="LOGIN")
        login_button.bind(on_press=self.login)
        register_button = MDFlatButton(text="Register New Account")
        register_button.bind(on_press=self.go_register)

        layout.add_widget(self.title_label)
        layout.add_widget(self.username)
        layout.add_widget(self.password)
        layout.add_widget(self.error_label)
        layout.add_widget(login_button)
        layout.add_widget(register_button)
        self.add_widget(layout)

    def login(self, instance):
        username = self.username.text.strip()
        password = self.password.text.strip()
        user = self.db.get_user(username)
        if user and Auth.verify_password(password, user[2]):
            self.manager.current = "database"
            self.manager.get_screen("database").set_user(user[0], username)
        else:
            self.error_label.text = "Invalid credentials"

    def go_register(self, instance):
        self.manager.current = "register"


# ---------------- Register Screen ----------------
class RegisterScreen(MDScreen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = Database()
        layout = MDBoxLayout(orientation='vertical', padding=50, spacing=20)

        self.username = MDTextField(hint_text="New Username")
        self.password = MDTextField(hint_text="New Password", password=True)
        self.error_label = MDLabel(text="", theme_text_color="Error")

        register_button = MDRaisedButton(text="Register")
        register_button.bind(on_press=self.register)
        back_button = MDFlatButton(text="Back to Login")
        back_button.bind(on_press=self.go_login)

        layout.add_widget(self.username)
        layout.add_widget(self.password)
        layout.add_widget(self.error_label)
        layout.add_widget(register_button)
        layout.add_widget(back_button)
        self.add_widget(layout)

    def register(self, instance):
        username = self.username.text.strip()
        password = self.password.text.strip()
        if not username or not password:
            self.error_label.text = "Fill all fields"
            return

        hashed_password = Auth.hash_password(password)
        if self.db.register_user(username, hashed_password):
            self.error_label.text = "Registration successful! Please log in."
        else:
            self.error_label.text = "Username already exists."

    def go_login(self, instance):
        self.manager.current = "login"

# ---------------- Database Screen ----------------
class DatabaseScreen(MDScreen):
    def set_user(self, user_id, username):
        """Store the logged-in user info."""
        self.user_id = user_id
        self.username = username
        print(f"Logged in as: {username} (ID: {user_id})")
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = Database()
        self.otp = OneTimePad()
        self.user_id = 1

        main_layout = MDBoxLayout(orientation="vertical")
        top_bar = MDTopAppBar(title="Database")
        top_bar.right_action_items = [["message", lambda x: self.go_chat()]]
        top_bar.left_action_items=[["logout", lambda x: self.logout()]]
        main_layout.add_widget(top_bar)

        layout = MDBoxLayout(orientation="vertical")
        self.doc_list = MDList()

        upload_button = MDRaisedButton(text="Upload Document")
        upload_button.bind(on_press=self.open_file_manager)

        clear_button = MDRaisedButton(text="Clear Database", md_bg_color=(1, 0, 0, 1))
        clear_button.bind(on_press=self.clear_database)

        layout.add_widget(self.doc_list)
        layout.add_widget(upload_button)
        layout.add_widget(clear_button)

        main_layout.add_widget(layout)
        self.add_widget(main_layout)
        self.populate_documents()

        self.file_manager = MDFileManager(exit_manager=self.exit_manager, select_path=self.upload_document)

    def populate_documents(self):
        self.doc_list.clear_widgets()
        docs = self.db.get_documents()
        for doc_id, doc_name, upload_time in docs:
            item = OneLineListItem(text=f"{doc_name} ({upload_time})")
            item.bind(on_press=lambda x, doc_id=doc_id: self.open_document(doc_id))
            self.doc_list.add_widget(item)

    def clear_database(self, instance):
        try:
            self.db.cursor.execute("DELETE FROM documents;")
            self.db.connection.commit()
            self.populate_documents()
            show_snackbar("Database cleared!")
        except Exception as e:
            show_snackbar(f"Clear error: {str(e)}")

    def open_file_manager(self, instance):
        self.file_manager.show(os.path.expanduser("~"))

    def exit_manager(self, *args):
        self.file_manager.close()

    def upload_document(self, path):
        try:
            with open(path, "rb") as file:
                content = file.read()
        except Exception as e:
            show_snackbar(f"File error: {str(e)}")
            self.file_manager.close()
            return

        import hashlib

        # ✅ Ask user for master password
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.textfield import MDTextField
        from kivymd.uix.button import MDFlatButton

        password_field = MDTextField(hint_text="Enter master password", password=True)

        def confirm_upload(*args):
            master_password = password_field.text.strip()
            if not master_password:
                show_snackbar("Password required!")
                return

            key = self.otp.generate_key(len(content))
            encrypted_file = self.otp.encrypt(content, key)
            print("Encrypted File:",encrypted_file)

            # 🔐 Encrypt the file key using the master password
            encrypted_key = encrypt_key(key, master_password)

            doc_name = os.path.basename(path)
            self.db.save_document(self.user_id, doc_name, encrypted_file, encrypted_key)
            show_snackbar("File encrypted and uploaded securely!")
            self.file_manager.close()
            self.populate_documents()
            dialog.dismiss()

        dialog = MDDialog(
            title="Secure Upload",
            text="Enter your master password to protect this file:",
            type="custom",
            content_cls=password_field,
            buttons=[
                MDFlatButton(text="Cancel", on_release=lambda *x: dialog.dismiss()),
                MDFlatButton(text="Upload", on_release=confirm_upload),
            ],
        )
        dialog.open()


    def open_document(self, doc_id):
        result = self.db.get_document(doc_id)
        if not result:
            show_snackbar("Document not found.")
            return

        doc_name, encrypted_file, encrypted_key = result

        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.textfield import MDTextField
        from kivymd.uix.button import MDFlatButton
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivymd.uix.label import MDLabel

        # 🔹 Create password input and error label
        password_field = MDTextField(
            hint_text="Enter master password",
            password=True,
            size_hint_y=None,
            height="48dp",
            helper_text_mode="on_error",
            pos_hint={"center_x": 0.5},
        )

        error_label = MDLabel(
            text="",
            theme_text_color="Error",
            halign="center",
            font_style="Caption",
            size_hint_y=None,
            height="20dp",
        )

        # 🔹 Vertical layout with padding and spacing
        layout = MDBoxLayout(
            orientation="vertical",
            spacing="12dp",
            padding=(10, 10, 10, 10),
            size_hint_y=None,
        )
        layout.bind(minimum_height=layout.setter("height"))
        layout.add_widget(password_field)
        layout.add_widget(error_label)

        def confirm_decrypt(*args):
            master_password = password_field.text.strip()
            if not master_password:
                password_field.error = True
                error_label.text = "Password required"
                return

            # Try to decrypt the file key first
            try:
                file_key = decrypt_key(encrypted_key, master_password)
            except Exception:
                # Wrong password
                password_field.error = True
                password_field.line_color_normal = (1, 0, 0, 1)
                error_label.text = "Wrong password"
                return

            # ✅ Clear any previous error
            password_field.error = False
            error_label.text = ""

            # Decrypt the file
            try:
                decrypted = self.otp.decrypt(encrypted_file, file_key)
                print("Decrypted File:",decrypted)

                filename = os.path.basename(doc_name)
                output_path = os.path.join(os.getcwd(), f"{filename}_decrypted")

                with open(output_path, "wb") as f:
                    f.write(decrypted)

                show_snackbar(f"✅ Decrypted file saved as '{output_path}'")

                # Auto open file
                import subprocess, sys
                try:
                    if sys.platform.startswith("win"):
                        os.startfile(output_path)
                    elif sys.platform.startswith("darwin"):
                        subprocess.call(("open", output_path))
                    else:
                        subprocess.call(("xdg-open", output_path))
                except Exception as e:
                    show_snackbar(f"File saved but could not be opened: {str(e)}")

            except Exception as e:
                password_field.error = True
                error_label.text = f"Decryption error: {str(e)}"

            dialog.dismiss()

        # 🔹 Dialog with proper layout separation (no overlapping)
        dialog = MDDialog(
            title="Decrypt File",
            type="custom",
            content_cls=layout,
            buttons=[
                MDFlatButton(text="Cancel", on_release=lambda *x: dialog.dismiss()),
                MDFlatButton(text="Decrypt", on_release=confirm_decrypt),
            ],
        )
        dialog.open()



    def go_chat(self):
        self.manager.current = "chat"

    def logout(self):
        # Clear any session-related data if needed
        self.manager.current = "login"  # Screen name of login screen



# ---------------- Main App ----------------
class SecureArmyChatApp(MDApp):
    def build(self):
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Green"
        sm = MDScreenManager()
        sm.add_widget(LoginScreen(name="login"))
        sm.add_widget(DatabaseScreen(name="database"))
        sm.add_widget(RegisterScreen(name="register"))
        return sm


if __name__ == "__main__":
    SecureArmyChatApp().run()
