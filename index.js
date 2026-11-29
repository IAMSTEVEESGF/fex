// language: JavaScript, file: index.js
require('dotenv').config();
const { Client, GatewayIntentBits, PermissionsBitField, ChannelType, EmbedBuilder } = require('discord.js');

const GUILD_ID = "PASTE_YOUR_SERVER_ID_HERE"; 

const client = new Client({ intents: [GatewayIntentBits.Guilds] });

client.once('clientReady', async () => {
    console.log(`[*] Logged in as ${client.user.tag}`);
    
    try {
        const guild = client.guilds.cache.get(GUILD_ID);
        if (!guild) return console.log(`[-] Bot not in server ${GUILD_ID}`);

        await guild.commands.create({
            name: 'build',
            description: 'Build a complete Discord server',
        });
        console.log(`[+] /build registered to guild.`);
    } catch (error) {
        console.error(error);
    }
});

client.on('interactionCreate', async interaction => {
    if (!interaction.isChatInputCommand()) return;
    if (interaction.commandName === 'build') {
        if (!interaction.member.permissions.has(PermissionsBitField.Flags.Administrator)) {
            return interaction.reply({ content: '❌ You need Administrator permissions.', ephemeral: true });
        }

        await interaction.deferReply();
        const guild = interaction.guild;

        const embed = new EmbedBuilder()
            .setTitle('🏗️ NEXUS SERVER BUILDER')
            .setDescription('⏳ Building your server...\n\n🛡️ Creating roles...\n⬜ Creating categories...\n⬜ Creating channels...\n⬜ Installing rules...')
            .setColor(0x2b2d31);

        const msg = await interaction.editReply({ embeds: [embed] });

        try {
            // 1. CREATE ROLES (Raw Hex Colors)
            await guild.roles.create({ name: 'Admin', colors: [0xFF0000], hoist: true });
            await guild.roles.create({ name: 'Moderator', colors: [0x0000FF], hoist: true });
            
            const mutePerms = new PermissionsBitField();
            mutePerms.remove(PermissionsBitField.Flags.SendMessages);
            await guild.roles.create({ 
                name: 'Muted', 
                colors: [0x36393F], 
                permissions: mutePerms
            });

            embed.setDescription('⏳ Building your server...\n\n✅ Creating roles...\n⏳ Creating categories...\n⬜ Creating channels...\n⬜ Installing rules...');
            await msg.edit({ embeds: [embed] });

            // 2. CREATE CATEGORIES AND CHANNELS
            const infoCat = await guild.channels.create({ name: 'INFORMATION', type: ChannelType.GuildCategory });
            const generalCat = await guild.channels.create({ name: 'GENERAL', type: ChannelType.GuildCategory });
            const voiceCat = await guild.channels.create({ name: 'VOICE', type: ChannelType.GuildCategory });

            // Info Channels
            await guild.channels.create({ name: 'rules', type: ChannelType.GuildText, parent: infoCat.id });
            await guild.channels.create({ name: 'announcements', type: ChannelType.GuildText, parent: infoCat.id });
            await guild.channels.create({ name: 'welcome', type: ChannelType.GuildText, parent: infoCat.id });

            // General Channels
            await guild.channels.create({ name: 'general-chat', type: ChannelType.GuildText, parent: generalCat.id });
            await guild.channels.create({ name: 'media', type: ChannelType.GuildText, parent: generalCat.id });
            await guild.channels.create({ name: 'bots', type: ChannelType.GuildText, parent: generalCat.id });

            // Voice Channels
            await guild.channels.create({ name: 'General VC', type: ChannelType.GuildVoice, parent: voiceCat.id });
            await guild.channels.create({ name: 'Gaming VC', type: ChannelType.GuildVoice, parent: voiceCat.id });

            embed.setDescription('⏳ Building your server...\n\n✅ Creating roles...\n✅ Creating categories...\n✅ Creating channels...\n⏳ Installing rules...');
            await msg.edit({ embeds: [embed] });

            // 3. INSTALL RULES
            const rulesChannel = guild.channels.cache.find(ch => ch.name === 'rules');
            if (rulesChannel) {
                const rulesEmbed = new EmbedBuilder()
                    .setTitle('📜 Server Rules')
                    .setDescription('1. Be respectful.\n2. No spam.\n3. Have fun.')
                    .setColor(0x00FF00);
                await rulesChannel.send({ embeds: [rulesEmbed] });
            }

            // DONE
            embed.setTitle('✅ BUILD COMPLETE')
                 .setDescription('Your server has been generated successfully.')
                 .setColor(0x00FF00);
            await msg.edit({ embeds: [embed] });

        } catch (error) {
            console.error(error);
            embed.setTitle('❌ BUILD FAILED')
                 .setDescription(`An error occurred: ${error.message}`)
                 .setColor(0xFF0000);
            await msg.edit({ embeds: [embed] });
        }
    }
});

client.login(process.env.DISCORD_TOKEN);
