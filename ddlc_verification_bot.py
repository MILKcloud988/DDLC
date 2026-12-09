import discord
from discord import app_commands
from discord.ext import commands

# -------------------- CONFIGURATION --------------------

BOT_TOKEN = "PASTE_YOUR_BOT_TOKEN_HERE"

VERIFICATION_CHANNEL_ID = 1579456351065604166

# These existing server roles are the selectable verification roles.
CHARACTER_ROLES = {
    "Monika": 1580067176944238724,
    "Sayori": 1580066338901073970,
    "Yuri": 1580065905126277260,
    "Natsuki": 1580066091554832434,
}

# -------------------------------------------------------

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


class CharacterRoleSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="Monika",
                value=str(CHARACTER_ROLES["Monika"]),
                emoji="💗",
                description="Choose Monika",
            ),
            discord.SelectOption(
                label="Sayori",
                value=str(CHARACTER_ROLES["Sayori"]),
                emoji="💙",
                description="Choose Sayori",
            ),
            discord.SelectOption(
                label="Yuri",
                value=str(CHARACTER_ROLES["Yuri"]),
                emoji="💜",
                description="Choose Yuri",
            ),
            discord.SelectOption(
                label="Natsuki",
                value=str(CHARACTER_ROLES["Natsuki"]),
                emoji="💚",
                description="Choose Natsuki",
            ),
        ]

        super().__init__(
            placeholder="Choose one or more characters...",
            min_values=0,
            max_values=len(options),
            options=options,
            custom_id="ddlc_character_role_select",
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.guild is None:
            await interaction.response.send_message(
                "Please use this menu inside the server.",
                ephemeral=True,
            )
            return

        guild = interaction.guild
        member = interaction.user

        # Only assign roles that are configured above.
        selected_ids = {int(value) for value in self.values}
        configured_ids = set(CHARACTER_ROLES.values())

        roles_to_add = []
        roles_to_remove = []

        for role_id in configured_ids:
            role = guild.get_role(role_id)

            if role is None:
                await interaction.response.send_message(
                    f"I couldn't find a configured character role (ID: {role_id}). "
                    "Please check that the role still exists.",
                    ephemeral=True,
                )
                return

            if role_id in selected_ids and role not in member.roles:
                roles_to_add.append(role)
            elif role_id not in selected_ids and role in member.roles:
                roles_to_remove.append(role)

        try:
            if roles_to_add:
                await member.add_roles(
                    *roles_to_add,
                    reason="DDLC self-service character role selection",
                )

            if roles_to_remove:
                await member.remove_roles(
                    *roles_to_remove,
                    reason="DDLC self-service character role update",
                )

        except discord.Forbidden:
            await interaction.response.send_message(
                "I don't have permission to manage these roles. "
                "Give me the Manage Roles permission and move my bot role "
                "above the four character roles.",
                ephemeral=True,
            )
            return
        except discord.HTTPException:
            await interaction.response.send_message(
                "Discord couldn't update your roles. Please try again.",
                ephemeral=True,
            )
            return

        if selected_ids:
            chosen = [
                name
                for name, role_id in CHARACTER_ROLES.items()
                if role_id in selected_ids
            ]
            message = "Your roles have been updated! 💗\nSelected: " + ", ".join(chosen)
        else:
            message = "Your character roles have been cleared."

        await interaction.response.send_message(message, ephemeral=True)


class CharacterRoleView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=900)
        self.add_item(CharacterRoleSelect())


class VerificationPanel(discord.ui.View):
    def __init__(self):
        # Persistent view: the Verify button keeps working after bot restarts.
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Verify & Choose Roles",
        style=discord.ButtonStyle.primary,
        emoji="💗",
        custom_id="ddlc_verify_choose_roles",
    )
    async def verify_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_message(
            "**Welcome to the Literature Club!** 🌸\n"
            "Choose any characters you want below. You can select multiple "
            "characters and come back later to change your choices.",
            view=CharacterRoleView(),
            ephemeral=True,
        )


@bot.event
async def on_ready():
    bot.add_view(VerificationPanel())

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s).")
    except discord.HTTPException as error:
        print(f"Could not sync slash commands: {error}")

    print(f"Logged in as {bot.user}.")


@bot.tree.command(
    name="setup_verification",
    description="Post the DDLC verification panel in the configured channel.",
)
@app_commands.checks.has_permissions(administrator=True)
async def setup_verification(interaction: discord.Interaction):
    channel = bot.get_channel(VERIFICATION_CHANNEL_ID)

    if channel is None:
        try:
            channel = await bot.fetch_channel(VERIFICATION_CHANNEL_ID)
        except discord.HTTPException:
            await interaction.response.send_message(
                "I couldn't find the configured verification channel. "
                "Check the channel ID and my channel permissions.",
                ephemeral=True,
            )
            return

    embed = discord.Embed(
        title="♡ Welcome to the Literature Club! ♡",
        description=(
            "Ready to join us? Click the button below to verify and choose "
            "your character roles!\n\n"
            "💗 **Monika**\n"
            "💙 **Sayori**\n"
            "💜 **Yuri**\n"
            "💚 **Natsuki**\n\n"
            "You can choose **multiple characters** and update your choices "
            "whenever you want."
        ),
        color=discord.Color.from_rgb(242, 141, 184),
    )
    embed.set_footer(text="Doki Doki Literature Club • Choose your roles ♡")

    try:
        await channel.send(embed=embed, view=VerificationPanel())
    except discord.Forbidden:
        await interaction.response.send_message(
            "I can't post in that channel. Give me View Channel, Send Messages, "
            "Embed Links, and Read Message History permissions there.",
            ephemeral=True,
        )
        return

    await interaction.response.send_message(
        f"Your DDLC verification panel was posted in {channel.mention}! 💗",
        ephemeral=True,
    )


@setup_verification.error
async def setup_verification_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError,
):
    if isinstance(error, app_commands.MissingPermissions):
        message = "Only server administrators can set up the verification panel."
    else:
        message = "Something went wrong while setting up the verification panel."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


if __name__ == "__main__":
    if BOT_TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
        raise SystemExit(
            "Add your Discord bot token to BOT_TOKEN at the top of this file."
        )

    bot.run(BOT_TOKEN)
